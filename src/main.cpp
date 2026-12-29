/**
 * @file main.cpp
 * @brief ESP8266 Ultrasonic Radar Security Detection System Firmware
 * 
 * Hardware Target: ESP8266 D1 / D1 R2 compatible board
 * Pin Assignments:
 *   - HC-SR04 TRIG : D5 (GPIO14)
 *   - HC-SR04 ECHO : D6 (GPIO12) via 1kΩ / 2kΩ voltage divider (5V -> 3.3V)
 *   - SG90 Signal  : D7 (GPIO13)
 *   - Common GND   : Connected across ESP8266, Sensor, and External 5V Servo PSU
 */

#include <Arduino.h>
#include <Servo.h>

// --- Pin Definitions ---
// ESP8266 GPIO pin mapping for D1 Uno form-factor:
//   D5 -> GPIO14 (HC-SR04 TRIG)
//   D6 -> GPIO12 (HC-SR04 ECHO via 5V->3.3V voltage divider)
//   D7 -> GPIO13 (SG90 Servo Signal)
constexpr uint8_t PIN_TRIG   = 14; // D5 / GPIO14
constexpr uint8_t PIN_ECHO   = 12; // D6 / GPIO12
constexpr uint8_t PIN_SERVO  = 13; // D7 / GPIO13

// --- Operational & Safety Constants ---
// Configurable sweep bounds (default 15° to 165° protects SG90 gear stops from stalling)
constexpr int SWEEP_MIN_ANGLE = 15;
constexpr int SWEEP_MAX_ANGLE = 165;
constexpr int SWEEP_STEP      = 1;     // Degrees per step

// Servo settling delay: time allowed for physical servo horn and mechanical vibrations
// to settle before triggering ultrasonic measurements (prevents motor noise and Doppler errors)
constexpr unsigned long SERVO_SETTLE_MS = 25;

// Ultrasonic parameters
constexpr unsigned long ECHO_TIMEOUT_US     = 25000; // 25ms timeout (~428 cm max distance)
constexpr float MIN_VALID_DISTANCE_CM       = 2.0f;   // HC-SR04 minimum physical range
constexpr float MAX_VALID_DISTANCE_CM       = 400.0f; // HC-SR04 reliable max range
constexpr int NUM_MEDIAN_SAMPLES            = 5;      // Take up to 5 samples per angle
constexpr unsigned long INTER_PING_DELAY_MS = 6;      // Wait 6ms for acoustic reverberation decay

// --- Global Objects and States ---
Servo radarServo;

int currentAngle = SWEEP_MIN_ANGLE;
int sweepDirection = 1; // +1 = forward (min -> max), -1 = reverse (max -> min)
bool isScanning = true;

// Non-blocking scan state machine
enum ScanState {
    SCAN_STATE_MOVE,
    SCAN_STATE_SETTLE,
    SCAN_STATE_MEASURE
};

ScanState scanState = SCAN_STATE_MOVE;
unsigned long stateTimer = 0;

/**
 * @brief Sorts a float array in-place using simple insertion sort (efficient for small N).
 */
void sortFloatArray(float arr[], int n) {
    for (int i = 1; i < n; i++) {
        float key = arr[i];
        int j = i - 1;
        while (j >= 0 && arr[j] > key) {
            arr[j + 1] = arr[j];
            j--;
        }
        arr[j + 1] = key;
    }
}

/**
 * @brief Performs a single clean HC-SR04 ultrasonic pulse and measures echo duration.
 * @param[out] distCm Output distance in cm if valid.
 * @param[out] errCode Output error status string if invalid.
 * @return true if valid reading obtained, false otherwise.
 */
bool singleUltrasonicPulse(float &distCm, const char* &errCode) {
    // 1. Ensure clean LOW state before trigger
    digitalWrite(PIN_TRIG, LOW);
    delayMicroseconds(4);

    // 2. Send clean 10µs HIGH trigger pulse
    digitalWrite(PIN_TRIG, HIGH);
    delayMicroseconds(10);
    digitalWrite(PIN_TRIG, LOW);

    // 3. Measure return echo pulse width with 25000µs timeout
    unsigned long duration = pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US);

    if (duration == 0) {
        distCm = -1.0f;
        errCode = "TIMEOUT";
        return false;
    }

    // Speed of sound at 20°C in dry air = 343.4 m/s = 0.03434 cm/µs
    // Round-trip distance formula: (duration * 0.03434) / 2.0
    float d = (static_cast<float>(duration) * 0.03434f) / 2.0f;

    // Reject impossible physical readings
    if (d < MIN_VALID_DISTANCE_CM || d > MAX_VALID_DISTANCE_CM) {
        distCm = -1.0f;
        errCode = "OUT_OF_RANGE";
        return false;
    }

    distCm = d;
    errCode = "OK";
    return true;
}

/**
 * @brief Gathers multiple ultrasonic samples, rejects noise, and calculates the median.
 * @param[out] medianDist Computed median distance in cm (-1.0 if invalid).
 * @param[out] validCount Number of valid readings gathered out of NUM_MEDIAN_SAMPLES.
 * @param[out] rawSamples Array storing all raw sample values for diagnostic telemetry.
 * @param[out] status Output status string ("OK", "TIMEOUT", "OUT_OF_RANGE").
 * @return true if at least one valid reading was obtained.
 */
bool measureRobustDistance(float &medianDist, int &validCount, float rawSamples[NUM_MEDIAN_SAMPLES], const char* &status) {
    float validSamples[NUM_MEDIAN_SAMPLES];
    validCount = 0;
    int timeoutCount = 0;

    for (int i = 0; i < NUM_MEDIAN_SAMPLES; i++) {
        const char* err = "OK";
        float singleDist = -1.0f;

        if (singleUltrasonicPulse(singleDist, err)) {
            rawSamples[i] = singleDist;
            validSamples[validCount++] = singleDist;
        } else {
            rawSamples[i] = -1.0f;
            if (strcmp(err, "TIMEOUT") == 0) {
                timeoutCount++;
            }
        }

        // Brief delay between pings allows previous ultrasonic wave train to dissipate
        if (i < NUM_MEDIAN_SAMPLES - 1) {
            delay(INTER_PING_DELAY_MS);
        }
    }

    if (validCount == 0) {
        medianDist = -1.0f;
        status = (timeoutCount > 0) ? "TIMEOUT" : "OUT_OF_RANGE";
        return false;
    }

    // Sort valid samples and extract median
    sortFloatArray(validSamples, validCount);
    if (validCount % 2 == 1) {
        medianDist = validSamples[validCount / 2];
    } else {
        medianDist = (validSamples[(validCount / 2) - 1] + validSamples[validCount / 2]) / 2.0f;
    }

    status = "OK";
    return true;
}

/**
 * @brief Transmit telemetry and diagnostics over UART.
 */
void reportTelemetry(int angle, float medianDist, int validCount, const float rawSamples[NUM_MEDIAN_SAMPLES], const char* status) {
    // 1. Primary telemetry packet for PC radar display
    // Format: RADAR:<angle>,<dist_cm>,<status>,<valid_count>
    Serial.print(F("RADAR:"));
    Serial.print(angle);
    Serial.print(',');
    if (strcmp(status, "OK") == 0) {
        Serial.print(medianDist, 1);
    } else {
        Serial.print(F("-1.0"));
    }
    Serial.print(',');
    Serial.print(status);
    Serial.print(',');
    Serial.println(validCount);

    // 2. Diagnostic packet comparing raw measurements with filtered median
    // Format: DIAG:A=<angle>,median=<val>,valid=<count>,raw=[s0;s1;s2;s3;s4]
    Serial.print(F("DIAG:A="));
    Serial.print(angle);
    Serial.print(F(",median="));
    if (strcmp(status, "OK") == 0) {
        Serial.print(medianDist, 1);
    } else {
        Serial.print(F("INVALID"));
    }
    Serial.print(F(",valid="));
    Serial.print(validCount);
    Serial.print(F(",raw=["));
    for (int i = 0; i < NUM_MEDIAN_SAMPLES; i++) {
        if (rawSamples[i] >= 0.0f) {
            Serial.print(rawSamples[i], 1);
        } else {
            Serial.print(F("X"));
        }
        if (i < NUM_MEDIAN_SAMPLES - 1) {
            Serial.print(';');
        }
    }
    Serial.println(']');
}

/**
 * @brief Handle incoming serial commands from the PC application.
 */
void processSerialCommands() {
    while (Serial.available() > 0) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        cmd.toUpperCase();

        if (cmd == "PAUSE" || cmd == "STOP") {
            isScanning = false;
            Serial.println(F("SYS:STATUS,PAUSED"));
        } else if (cmd == "RESUME" || cmd == "START") {
            isScanning = true;
            scanState = SCAN_STATE_MOVE;
            Serial.println(F("SYS:STATUS,SCANNING"));
        } else if (cmd == "PING") {
            Serial.println(F("SYS:PONG"));
        } else if (cmd.startsWith("GOTO:")) {
            int targetAngle = cmd.substring(5).toInt();
            if (targetAngle >= 0 && targetAngle <= 180) {
                isScanning = false;
                radarServo.write(targetAngle);
                currentAngle = targetAngle;
                delay(100); // Allow servo to reach target
                Serial.print(F("SYS:POS,"));
                Serial.println(targetAngle);
            }
        } else if (cmd == "MEASURE") {
            // Trigger a single-point calibration measurement at current servo position
            float medianDist = -1.0f;
            int validCount = 0;
            float rawSamples[NUM_MEDIAN_SAMPLES];
            const char* status = "OK";
            measureRobustDistance(medianDist, validCount, rawSamples, status);
            reportTelemetry(currentAngle, medianDist, validCount, rawSamples, status);
        }
    }
}

void setup() {
    // Initialize serial communication
    Serial.begin(115200);
    delay(100);

    Serial.println();
    Serial.println(F("=================================================="));
    Serial.println(F("SYS:BOOT,ESP8266 Ultrasonic Radar Security System (Median Filter v2.0)"));
    Serial.println(F("SYS:PIN_TRIG=GPIO14(D5),PIN_ECHO=GPIO12(D6),PIN_SERVO=GPIO13(D7)"));
    Serial.println(F("SYS:BAUD=115200,SWEEP=[15..165] deg,SAMPLES=5_MEDIAN"));
    Serial.println(F("=================================================="));

    // Configure GPIO pins
    pinMode(PIN_TRIG, OUTPUT);
    digitalWrite(PIN_TRIG, LOW);

    // ECHO pin is input (connected via voltage divider 5V -> 3.3V)
    pinMode(PIN_ECHO, INPUT);

    // Attach servo to D7 (GPIO13)
    radarServo.attach(PIN_SERVO, 544, 2400);

    // Initialize servo position
    radarServo.write(currentAngle);
    delay(300); // Initial alignment delay

    scanState = SCAN_STATE_MOVE;
}

void loop() {
    // Check for user or PC control commands
    processSerialCommands();

    // Non-blocking scan state machine
    if (isScanning) {
        switch (scanState) {
            case SCAN_STATE_MOVE:
                // Step 1: Position servo to target angle
                radarServo.write(currentAngle);
                stateTimer = millis();
                scanState = SCAN_STATE_SETTLE;
                break;

            case SCAN_STATE_SETTLE:
                // Step 2: Settle interval - do not measure while the servo is moving or vibrating
                if (millis() - stateTimer >= SERVO_SETTLE_MS) {
                    scanState = SCAN_STATE_MEASURE;
                }
                break;

            case SCAN_STATE_MEASURE: {
                // Step 3: Multi-sample ultrasonic measurement with median noise rejection
                float medianDist = -1.0f;
                int validCount = 0;
                float rawSamples[NUM_MEDIAN_SAMPLES];
                const char* status = "OK";

                measureRobustDistance(medianDist, validCount, rawSamples, status);

                // Step 4: Emit telemetry and diagnostic streams
                reportTelemetry(currentAngle, medianDist, validCount, rawSamples, status);

                // Step 5: Advance sweep angle
                currentAngle += (sweepDirection * SWEEP_STEP);

                // Reverse direction at configurable boundaries
                if (currentAngle >= SWEEP_MAX_ANGLE) {
                    currentAngle = SWEEP_MAX_ANGLE;
                    sweepDirection = -1;
                } else if (currentAngle <= SWEEP_MIN_ANGLE) {
                    currentAngle = SWEEP_MIN_ANGLE;
                    sweepDirection = 1;
                }

                // Ready for next angular increment
                scanState = SCAN_STATE_MOVE;
                break;
            }
        }
    }

    // Keep ESP8266 internal watchdog and background network tasks happy
    yield();
}
