# Arduino-Based Radar Security Detection System 🚨

A real-time ultrasonic radar security detection system developed using an ESP8266 D1-compatible microcontroller, HC-SR04 ultrasonic sensor and SG90 servo motor. The system performs automated scanning, measures object distances and displays detected objects through a Python-based radar monitoring interface.

## 📌 Project Overview

The Radar Security Detection System is an embedded systems project designed to detect nearby objects and monitor their positions using ultrasonic sensing technology.

A servo motor rotates the ultrasonic sensor across a defined scanning range. Distance measurements are transmitted to a computer through serial communication, where Python and Matplotlib visualize the detected objects in a real-time radar interface.

## 📸 Project Demonstration

### Hardware Setup

![Hardware Setup](Images/hardware_setup.png)

### Radar Monitoring Interface

![Radar Display](Images/radar_display.png)

*Note: The displayed radar screenshot demonstrates the software's simulated mode.*

## 🔌 Circuit Diagram

The following diagram illustrates the hardware connections between the Arduino Uno, HC-SR04 ultrasonic sensor and SG90 servo motor.

![Arduino Radar Circuit Diagram](Images/circuit_diagram.png)

## 🎯 Project Objectives

- Develop an automated radar scanning system.
- Detect nearby objects using ultrasonic technology.
- Measure distances between the sensor and detected objects.
- Visualize object positions using a real-time radar interface.
- Generate visual security alerts when objects enter a configurable detection threshold.
- Integrate embedded programming with Python-based monitoring.

## ⚙️ Hardware Components

| Component | Purpose |
|---|---|
| ESP8266 D1-compatible board | Main controller |
| HC-SR04 Ultrasonic Sensor | Object detection and distance measurement |
| SG90 Servo Motor | Automated sensor rotation |
| Resistors (1kΩ and 2kΩ) | Voltage divider for ECHO signal |
| External 5V power supply | Servo power |
| Jumper wires | Hardware connections |

## 💻 Software & Technologies

- Embedded C++
- Arduino Framework
- Python
- Matplotlib
- NumPy
- PySerial
- PlatformIO
- Visual Studio Code

## 🏗️ System Architecture

The system operates through three main stages:

**1. Object Detection**

The HC-SR04 ultrasonic sensor sends ultrasonic waves and measures the returning echo to calculate object distance.

**2. Automated Scanning**

The SG90 servo motor rotates the sensor between 15° and 165°, allowing the system to scan its surroundings.

**3. Real-Time Visualization**

The ESP8266 transmits angle and distance information through serial communication. A Python application receives the data and displays detected objects on a semicircular radar interface.

## 🔌 Circuit Connections

| Component | Pin | ESP8266 D1 Pin |
|---|---|---|
| HC-SR04 | TRIG | D5 |
| HC-SR04 | ECHO | D6 (through voltage divider) |
| HC-SR04 | VCC | 5V |
| HC-SR04 | GND | GND |
| SG90 | Signal | D7 |
| SG90 | VCC | External 5V |
| SG90 | GND | Common GND |

**Hardware Safety:**
- Never connect the HC-SR04 5V ECHO output directly to an ESP8266 GPIO.
- Use the 1kΩ and 2kΩ voltage divider.
- Power the servo using a suitable external regulated 5V supply.
- Connect all grounds together.

See [WIRING.md](WIRING.md) for detailed wiring information.

## 📡 Key Features

- Automated 180-degree scanning range (15°–165°).
- Ultrasonic distance measurement.
- Multiple-sample median filtering to reduce measurement noise.
- Real-time radar visualization.
- Adjustable security detection threshold.
- Visual intrusion alerts.
- Serial communication between hardware and computer.
- Simulated demonstration mode.
- Automated software tests.

## 🛠️ Installation & Setup

### Requirements

- Python 3.8 or above.
- Visual Studio Code.
- PlatformIO extension.
- Compatible ESP8266 D1 board.
- Required hardware components.

### 1. Clone the Repository

```bash
git clone https://github.com/nishalvc/Arduino-Radar-Security-System.git
```

### 2. Open the Project

Open the downloaded project folder in Visual Studio Code.

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Upload Firmware

Open the project using PlatformIO and upload the firmware to the ESP8266 D1-compatible board.

The default PlatformIO environment is `d1_mini`. Select the appropriate environment if your board is a different supported revision.

### 5. Run the Radar Monitoring Application

```bash
python pc_radar.py
```

For a simulated demonstration without hardware:

```bash
python pc_radar.py --demo
```

## 🧪 Testing

Run the automated tests using:

```bash
python -m unittest test_radar.py
```

The project also includes a demo smoke test:

```bash
python test_demo_run.py
```

## 🔮 Future Improvements

- Integrate additional sensors for improved detection.
- Add wireless monitoring capabilities.
- Develop a mobile monitoring application.
- Implement object classification.
- Improve detection accuracy and scanning performance.
- Add notifications for detected security threats.

## 👨‍💻 Developer

**Nishal VC**

B.Tech Computer Science and Engineering Student

Interested in Embedded Systems, Cybersecurity, Networking and Software Development.

## 📄 License

This project is available under the MIT License.