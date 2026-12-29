# Testing and Results

## Firmware Build

The project firmware was built using PlatformIO with the ESP8266 `d1_mini` environment. The build completed successfully in the development setup.

## Functional Checks

The firmware is designed to perform the following operations:

1. Move the servo between 15° and 165° and reverse the scan direction at the limits.
2. Trigger the HC-SR04 and calculate distance from the echo pulse duration.
3. Collect up to five samples per scan angle and calculate a median from valid samples.
4. Report the angle, distance, measurement status, and valid-sample count over serial.
5. Send diagnostic output showing the raw samples and filtered result.
6. Accept serial commands to pause, resume, move to a selected angle, ping the controller, and request a measurement.

## Result

A successful PlatformIO build confirms that the current firmware compiles for the configured ESP8266 `d1_mini` environment. Actual sensor accuracy, servo movement, and end-to-end radar display performance should be confirmed on the physical hardware.

Record measured distance comparisons, test conditions, photographs, and screenshots here after completing hardware tests. Do not report accuracy values or test outcomes unless they have been measured.
