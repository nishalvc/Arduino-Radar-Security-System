# ESP8266 Ultrasonic Radar Security Detection System

A complete hardware-software radar scanning and intrusion detection system featuring an **ESP8266 D1-compatible board**, an **HC-SR04 ultrasonic sensor**, an **SG90 servo motor**, and a live **cyber-themed semicircular PC radar display** built in Python with Matplotlib.

---

## 1. System Overview & Architecture

```
 +------------------------+                      +--------------------------+
 |  SG90 Servo + HC-SR04  |                      |        Windows PC        |
 |  Mechanical Scanner    |                      |                          |
 |                        |                      |  [pc_radar.py]           |
 |  • Sweeps 15° - 165°   |   115200 Baud UART   |  • Polar Semicircular GUI|
 |  • Measures Distance   | -------------------> |  • Phosphor Fading Echoes|
 |  • Voltage Divider In  |  USB-to-Serial Cable |  • Security Threshold Arc|
 |  • Non-blocking State  |                      |  • Intrusion Alarm Alert |
 +------------------------+                      +--------------------------+
```

### Live Radar Display Interface
![Radar Display Preview](radar_preview.png)

---

## 2. Hardware Requirements & Pinout

### Components
1. **ESP8266 D1-compatible board** (Arduino Uno form-factor).
2. **HC-SR04** Ultrasonic Distance Sensor.
3. **SG90** 9g Micro Servo Motor.
4. **Resistors for 5V -> 3.3V Voltage Divider**:
   - $1 \times 1\,\text{k}\Omega$ ($R_1$)
   - $1 \times 2\,\text{k}\Omega$ ($R_2$, or two $1\,\text{k}\Omega$ resistors in series)
5. **External Regulated 5V DC Power Supply** (5V, $\ge 1\,\text{A}$) for the SG90 servo motor.
6. Breadboard and jumper wires.

### Wiring Summary

| Module Pin | Board Pin | ESP8266 GPIO | Electrical Level |
| :--- | :--- | :--- | :--- |
| **HC-SR04 TRIG** | **D5** | **GPIO14** | 3.3V Out from ESP8266 |
| **HC-SR04 ECHO** | **D6** | **GPIO12** | **3.33V In via 1kΩ/2kΩ divider** |
| **SG90 Signal** | **D7** | **GPIO13** | 3.3V PWM from ESP8266 |
| **Common GND** | **GND** | **GND** | Tied to ESP8266, sensor, & servo PSU |
| **SG90 Power** | **External +5V** | — | **DO NOT power from ESP8266 3.3V** |

*For complete wiring diagrams, schematic visuals, and electrical proofs, refer to [WIRING.md](file:///c:/Users/mabrook/Documents/project/WIRING.md).*

---

## 3. Board Profile & PlatformIO Configuration

ESP8266 boards in the Arduino Uno footprint exist in several revisions (such as **Wemos D1 R1**, **Wemos D1 R2**, and third-party clones). Because the exact revision is provisional until confirmed with your physical board:

The default configuration in [platformio.ini](file:///c:/Users/mabrook/Documents/project/platformio.ini) targets:
- **`d1_r2`** (Wemos D1 R2 - default)

Alternative environments provided in [platformio.ini](file:///c:/Users/mabrook/Documents/project/platformio.ini):
- **`d1`** (Wemos D1 R1)
- **`d1_mini`** (Wemos D1 Mini)
- **`esp12e`** (Generic ESP-12E module)

To build for a specific profile:
```bash
# Build default (d1_r2)
pio run

# Build for D1 R1
pio run -e d1

# Build for D1 Mini
pio run -e d1_mini
```

---

## 4. Software Installation & Dependencies

### Python PC Requirements
Ensure Python 3.10+ is installed on your Windows machine, then install the required dependencies:
```bash
pip install -r requirements.txt
```
Dependencies:
- `pyserial`: Serial communication with the ESP8266.
- `matplotlib`: Polar radar plotting, real-time animation, and UI widgets.
- `numpy`: Numerical coordinate conversion and array transformations.
- `platformio`: Command-line build and flashing tool for embedded firmware.

---

## 5. Building & Uploading the Firmware

### Step 1: Connect Hardware
1. Connect the ESP8266 board to the Windows PC via a USB cable.
2. Note the COM port assigned by Windows Device Manager (e.g., `COM3`, `COM4`).

### Step 2: Build the Firmware
Compile the project with PlatformIO:
```bash
pio run
```

### Step 3: Flash to ESP8266
Upload the compiled binary to the connected board:
```bash
pio run --target upload
```
*(If multiple COM ports exist, specify `--upload-port COMx`)*

### Step 4: Monitor Serial Output (Optional)
Verify the boot message and telemetry in the terminal:
```bash
pio device monitor -b 115200
```
Expected boot message:
```text
SYS:BOOT,ESP8266 Ultrasonic Radar Security System
SYS:PIN_TRIG=GPIO14(D5),PIN_ECHO=GPIO12(D6),PIN_SERVO=GPIO13(D7)
RADAR:90,45.2,OK
RADAR:91,45.1,OK
```

---

## 6. Launching the PC Radar Display

### Live Serial Mode
Launch the live display:
```bash
# Auto-detects connected COM port:
python pc_radar.py

# Or specify your port explicitly:
python pc_radar.py --port COM3

# List all available COM ports:
python pc_radar.py --list
```

### Automated Software Verification
Run the test suites to verify radar state logic, threat alarms, and live GUI frame updates:
```bash
python test_radar.py
python test_demo_run.py
```

### Simulated Demo Mode (No Hardware Required)
If you wish to test the radar GUI before wiring physical hardware:
```bash
python pc_radar.py --demo
```
In demo mode, synthetic moving targets appear on the display, demonstrating the sweep beam, phosphor fading, alarm threshold line, and intrusion alerts.

### Interactive Features & Controls:
1. **Radar Sweep Beam**: Shows real-time angle of the servo beam.
2. **Phosphor Persistence**: Displays past detected obstacles that gradually decay and fade over time.
3. **Interactive Alarm Slider**: Adjust the safety threshold perimeter (10 cm – 180 cm) directly on the UI slider.
4. **Intrusion Alarm**: When any target enters within the threshold range:
   - Target is highlighted in high-visibility bright red with a pulsating halo.
   - The top banner triggers a red **🚨 INTRUSION ALERT 🚨** displaying the target's exact bearing and range.

---

## 7. Serial Protocol & Telemetry Specification

The ESP8266 firmware transmits telemetry packets over UART at **115200 baud, 8N1**:

### Primary Data Telemetry Packet
```
RADAR:<angle>,<distance_cm>,<status>,<valid_count>\r\n
```
- `<angle>`: Integer (15 to 165 degrees).
- `<distance_cm>`: Filtered median distance (float to 1 decimal place), or `-1.0` if invalid.
- `<status>`:
  - `OK`: Valid echo received within bounds ($2.0\,\text{cm} \le d \le 400.0\,\text{cm}$).
  - `TIMEOUT`: No echo detected within 25 ms (~4.3 m max range).
  - `OUT_OF_RANGE`: Reading was outside valid physical range ($<2.0\,\text{cm}$ or $>400.0\,\text{cm}$).
- `<valid_count>`: Number of valid readings gathered out of 5 median samples (e.g., `5`).

### Real-Time Diagnostic Stream
```
DIAG:A=<angle>,median=<val>,valid=<count>,raw=[<s0>;<s1>;<s2>;<s3>;<s4>]\r\n
```
Compares the raw acoustic pings with the sorted median value, allowing real-time noise observation.

### System Control Commands (PC to ESP8266)
The firmware listens for ASCII control commands over UART:
- `PAUSE` or `STOP`: Temporarily pauses the servo sweep.
- `RESUME` or `START`: Resumes continuous sweeping.
- `PING`: Responds with `SYS:PONG`.
- `GOTO:<angle>`: Directly moves the servo to a specified angle and holds (e.g., `GOTO:90`).
- `MEASURE`: Triggers a 5-sample median measurement burst at the current servo position.

---

## 8. Sensor Calibration Procedure (20 cm, 50 cm, 100 cm)

An automated interactive calibration utility is built directly into the PC software:

```bash
python pc_radar.py --port COM3 --calibrate
```

### Manual Calibration Procedure:
1. Place a large, flat, rigid target (e.g. hardcover book or clipboard) perpendicular to the HC-SR04 transducers.
2. Measure the physical distance using a tape measure at 20 cm, 50 cm, and 100 cm.
3. Compare the raw samples (`raw=[...]`) with the reported `median`.
4. Calculate the median error at each benchmark:
   $$\text{Error} = \text{Measured Median} - \text{True Distance}$$
5. **Diagnosing Residual Errors:**
   - **Consistent proportional error (e.g. +3% across all distances):** Ambient temperature differs from $20^\circ\text{C}$. Adjust the speed of sound factor in `src/main.cpp` ($v = 331.3 + 0.6 \times T$).
   - **Erratic short readings (< 10 cm regardless of distance):** Physical acoustic reflection from the servo horn, wiring, or mounting bracket entering the 15° beam cone, or electrical ripple from the servo motor.
   - **Intermittent timeouts:** Poor acoustic reflectivity of the target (e.g. soft cloth, tilted angles) or insufficient 5V supply voltage to the HC-SR04 VCC pin.

---

## 8. Troubleshooting & Common Pitfalls

1. **ESP8266 Resets When Servo Moves (Brownout):**
   - *Cause*: Servo powered from ESP8266 3.3V rail or USB power line without enough current capacity.
   - *Fix*: Power the SG90 from a dedicated 5V 1A+ supply, and confirm all grounds are connected together.
2. **Servo Vibrates or Stalls at Extremes:**
   - *Cause*: SG90 physical gear stops hit at 0° or 180°.
   - *Fix*: The firmware defaults to safe angles between $15^\circ$ and $165^\circ$. Do not force SG90 past its physical limits.
3. **HC-SR04 Always Returns TIMEOUT:**
   - Check that HC-SR04 VCC is connected to +5V (it requires 5V to reliably trigger ultrasonic transducers).
   - Verify that the voltage divider is connected correctly to D6 (GPIO12).
4. **Serial Port Permission Denied:**
   - Ensure the PlatformIO serial monitor or other terminal programs are closed before running `python pc_radar.py`.
