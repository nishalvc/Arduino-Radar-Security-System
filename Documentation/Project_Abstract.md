# Project Abstract

## ESP8266 Ultrasonic Radar Security Detection System

The ESP8266 Ultrasonic Radar Security Detection System is a scanning distance-detection project that uses an HC-SR04 ultrasonic sensor mounted on an SG90 servo motor. The servo moves the sensor through a defined angular range, while the ultrasonic sensor measures the distance to objects in front of it. The ESP8266 processes these measurements and sends angle and distance information through serial communication to a computer-based radar display.

To improve measurement stability, the firmware takes multiple readings at each scan angle and calculates their median. It also reports measurement status and diagnostic information, allowing invalid readings and sensor timeouts to be identified. The system includes serial commands for pausing and resuming the scan, moving the servo to a requested angle, and taking a measurement.

The project demonstrates embedded programming, ultrasonic distance measurement, servo control, serial communication, and basic sensor-data filtering. It can be used as an educational prototype for object detection and radar-style visualisation. It is not a certified security or intrusion-alarm system.
