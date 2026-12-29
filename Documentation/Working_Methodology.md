# Working Methodology

## 1. System Overview

The system uses an ESP8266-compatible development board to control an HC-SR04 ultrasonic sensor and an SG90 servo motor. The sensor is mounted so that the servo can rotate it across a scanning area. The ESP8266 measures the distance at each angular position and transmits the results to a computer over the serial connection.

## 2. Servo Scanning

The firmware moves the servo from 15° to 165° in 1° increments. When it reaches either boundary, the scan direction is reversed. A short settling interval is provided after each servo movement before the distance measurement begins.

## 3. Ultrasonic Measurement

For each measurement, the ESP8266 sends a short trigger pulse to the HC-SR04 and measures the duration of the returned echo pulse. The firmware uses the echo duration to calculate the distance. Readings outside the configured range, or readings that time out, are marked as invalid.

## 4. Median Filtering

The firmware attempts to collect five samples at each angle. It sorts the valid samples and selects the median value (or averages the two middle values when the valid sample count is even). This helps reduce the effect of occasional noisy measurements.

## 5. Serial Communication

The firmware sends radar data in the format:

`RADAR:<angle>,<distance_cm>,<status>,<valid_count>`

It also sends diagnostic information beginning with `DIAG:`. The computer-side radar application can use the serial data to display the scan.

## 6. Serial Commands

The firmware supports the following commands:

- `PAUSE` or `STOP` — pause scanning.
- `RESUME` or `START` — resume scanning.
- `PING` — return a `SYS:PONG` response.
- `GOTO:<angle>` — move the servo to an angle from 0° to 180° and pause automatic scanning.
- `MEASURE` — take a measurement at the current servo position.

## 7. Scan Cycle

The scan is managed using a non-blocking state machine with three states: move the servo, wait for the servo to settle, and measure/report the distance. The cycle then advances to the next angle and repeats.
