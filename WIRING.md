# Hardware Wiring & Safety Guide: Ultrasonic Radar Security System

This document outlines the wiring schematic, pin assignments, electrical calculations, and safety rules for the ESP8266 Ultrasonic Radar Security Detection System.

---

## 1. Critical Safety & Power Rules

> [!CAUTION]
> **NEVER apply 5V directly to ESP8266 GPIO pins.**
> The ESP8266 microcontroller operates at 3.3V logic. Connecting the HC-SR04 ECHO pin (5V output) directly to an ESP8266 GPIO pin will degrade or permanently destroy the input protection diodes and silicon.

> [!WARNING]
> **DO NOT power the SG90 servo motor from an ESP8266 GPIO pin or the 3.3V onboard regulator.**
> - The SG90 servo draws peak stall currents between 500 mA and 800 mA during movement and direction reversal.
> - The ESP8266 onboard 3.3V LDO regulator cannot supply this current, resulting in brownouts, CPU resets, and erratic sensor behavior.
> - Power the SG90 from a dedicated regulated 5V DC power source (e.g., external 5V 1A–2A power adapter or battery pack with common ground).

> [!IMPORTANT]
> **COMMON GROUND (GND) IS MANDATORY:**
> All grounds must be tied together:
> 1. ESP8266 GND
> 2. HC-SR04 Sensor GND
> 3. External Servo Supply GND
> 4. Voltage Divider GND

---

## 2. Pin Mapping & Interconnect Table

| Component | Component Pin | ESP8266 D1 Pin | ESP8266 GPIO | Description / Notes |
| :--- | :--- | :--- | :--- | :--- |
| **HC-SR04** | **VCC** | External 5V or 5V Pin | — | Power supply (+5V DC) |
| **HC-SR04** | **GND** | GND | — | Common Ground |
| **HC-SR04** | **TRIG** | **D5** | **GPIO14** | Active-high 10µs trigger pulse (3.3V is accepted by HC-SR04) |
| **HC-SR04** | **ECHO** | *Via Voltage Divider* | — | 5V pulse out -> enters 1 kΩ resistor |
| *Divider Junction* | — | **D6** | **GPIO12** | Scaled down to safe ~3.33V logic |
| **SG90 Servo** | **VCC (Red)** | External +5V PSU | — | **DO NOT** use ESP8266 3.3V rail |
| **SG90 Servo** | **GND (Brown/Black)**| Common GND | — | Tied to ESP8266 GND and External PSU GND |
| **SG90 Servo** | **Signal (Orange/Yellow)**| **D7** | **GPIO13** | PWM control pulse (50 Hz / 544µs–2400µs) |

---

## 3. HC-SR04 ECHO Voltage Divider Circuit

The HC-SR04 ECHO pin outputs a 5V logic signal when an echo is detected. To safely step this down to ESP8266 3.3V logic, a resistive voltage divider is placed between the ECHO pin and GND.

### Schematic

```
 HC-SR04 ECHO Pin (5.0V output)
          |
          |
        [ R1: 1.0 kΩ ]
          |
          +---------------------> ESP8266 D6 (GPIO12) [Safe 3.33V Logic Level]
          |
        [ R2: 2.0 kΩ ]
          |
          |
         GND (Common Ground)
```

### Voltage Calculation

Using standard voltage division formula:

$$V_{out} = V_{in} \times \frac{R_2}{R_1 + R_2}$$

$$V_{out} = 5.0\,\text{V} \times \frac{2000\,\Omega}{1000\,\Omega + 2000\,\Omega} = 5.0\,\text{V} \times \frac{2}{3} \approx 3.333\,\text{V}$$

- **High-state Voltage:** 3.33V (well within ESP8266 3.3V CMOS logic HIGH specifications, typically $\ge 0.75 \times VDD = 2.475\,\text{V}$).
- **Low-state Voltage:** 0.0V.
- **Current draw from ECHO pin:** $I = \frac{5\,\text{V}}{3000\,\Omega} \approx 1.67\,\text{mA}$ (well within HC-SR04 output drive capacity).

---

## 4. Complete System Schematic Diagram

```
                 +---------------------------+
                 |    External 5V DC Supply  |
                 |     (e.g., 5V 1A - 2A)    |
                 +-------------+-------------+
                               |
             +5V Rail ---------+-----------------+
                               |                 |
             GND Rail ---------+-----------+     |
                               |           |     |
                               |           |     |
   +---------------------------+--+        |     |
   |                              |        |     |
   |   ESP8266 D1 Board           |        |     |
   |                              |        |     |
   |   5V Input  <----------------+        |     |
   |   GND       <-------------------------+     |
   |                              |        |     |
   |   D5 (GPIO14) -------------->|--+     |     |
   |   D6 (GPIO12) <-----------+  |  |     |     |
   |   D7 (GPIO13) --------+   |  |  |     |     |
   +-----------------------|---|--+  |     |     |
                           |   |     |     |     |
                           |   |     |     |     |
             +-------------+   |     |     |     |
             |                 |     |     |     |
             |  SG90 Servo     |     |     |     |
             |  +-----------+  |     |     |     |
             +->| Signal    |  |     |     |     |
                | VCC (+5V) |<-+-----+-----+-----+
                | GND       |<-+-----+
                +-----------+  |     |
                               |     |
             +-----------------+     |
             |                       |
             |  HC-SR04 Sensor       |
             |  +-----------+        |
             |  | VCC (+5V) |<-------+
             +->| TRIG      |
                | ECHO      |---+
                | GND       |   |
                +-----------+   |
                                |
                              [1 kΩ]
                                |
                                +----> ESP8266 D6 (GPIO12)
                                |
                              [2 kΩ]
                                |
                               GND
```

---

## 5. Board Identification & Pin Mapping Reference

Because ESP8266 Uno-shaped boards exist in multiple revisions (Wemos D1 R1, Wemos D1 R2, and unbranded clones), verify how your board silkscreen maps to GPIO numbers:

| Board Pin Name | ESP8266 GPIO (D1 R2 / D1 Mini) | ESP8266 GPIO (D1 R1) | Function in this Project |
| :--- | :--- | :--- | :--- |
| **D5** | **GPIO14** | GPIO14 | HC-SR04 TRIG (Trigger Pulse Output) |
| **D6** | **GPIO12** | GPIO12 | HC-SR04 ECHO (Echo Pulse Input via 3.3V divider) |
| **D7** | **GPIO13** | GPIO13 | SG90 Servo PWM Signal Control |

*In `platformio.ini` and `src/main.cpp`, build flags `-D D5=14 -D D6=12 -D D7=13` ensure deterministic pin assignment across all compiler environments.*
