# Hardware Requirements

## Main Components

| Component | Purpose |
|---|---|
| ESP8266 development board (D1 mini-compatible configuration) | Main controller; processes sensor readings and controls the servo |
| HC-SR04 ultrasonic sensor | Measures the distance to objects |
| SG90 servo motor | Rotates the ultrasonic sensor through the scan range |
| 1 kΩ resistor | Part of the HC-SR04 ECHO voltage divider |
| 2 kΩ resistor | Part of the HC-SR04 ECHO voltage divider |
| Regulated 5 V supply for the servo | Supplies the servo motor |
| Jumper wires and suitable mounting base | Provide connections and mechanical support |
| Computer with the radar display application | Receives serial data and visualises measurements |

## Firmware Pin Assignments

The firmware uses these ESP8266 GPIO assignments:

| Signal | ESP8266 pin label | GPIO |
|---|---:|---:|
| HC-SR04 TRIG | D5 | GPIO14 |
| HC-SR04 ECHO | D6 | GPIO12 |
| SG90 signal | D7 | GPIO13 |

## Electrical Notes

- The HC-SR04 ECHO output is typically 5 V. The firmware comments specify a 1 kΩ / 2 kΩ voltage divider between ECHO and the ESP8266 input to reduce the signal to approximately 3.3 V. Connect the divider output node to GPIO12 and connect the lower resistor to ground.
- Use a suitable regulated 5 V supply for the SG90 servo rather than powering it from the ESP8266 3.3 V pin.
- Connect the grounds of the ESP8266, sensor, and external servo supply together.
- Check the exact board pin labels and power requirements before wiring. The PlatformIO environment in this repository is configured as `d1_mini`; confirm that this matches the physical board being used.

## Software

- Visual Studio Code
- PlatformIO IDE extension
- PlatformIO ESP8266 platform
- Arduino framework for ESP8266
- Servo library
- Python radar display application, if using the computer visualisation component
