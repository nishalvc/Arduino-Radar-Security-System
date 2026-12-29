#!/usr/bin/env python3
"""
Ultrasonic Radar Security Detection System - PC Live Monitor
============================================================
Features:
  - Semicircular polar radar display (0° to 180°)
  - Real-time sweep beam and phosphor fading echo trail
  - Configurable security detection threshold with visual danger perimeter
  - Intrusion security alarm banner & visual threat tracking
  - Selectable serial port with automatic port enumeration and simulated demo mode
  - High-performance non-blocking threaded serial architecture
"""

import argparse
import math
import sys
import threading
import time
from collections import deque

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Slider, Button
import numpy as np

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False


# ==============================================================================
# Global Radar Data Model & Thread-Safe State
# ==============================================================================
class RadarState:
    def __init__(self, max_history=180, default_threshold=60.0, max_range=200.0, show_diag=False):
        self.lock = threading.Lock()
        self.current_angle_deg = 90.0
        self.current_distance_cm = -1.0
        self.current_status = "INITIALIZING"
        self.valid_count = 0
        self.last_diag = ""
        self.show_diag = show_diag
        self.sweep_direction = 1  # +1 = increasing, -1 = decreasing
        self.security_threshold = default_threshold
        self.max_display_range = max_range
        self.connection_info = "DISCONNECTED"
        self.is_connected = False
        self.is_demo = False
        self.alert_active = False
        self.last_threat_info = None
        self.packets_received = 0
        self.last_packet_time = time.time()

        # History buffers for phosphor persistence effect
        # Store tuples: (theta_rad, distance_cm, timestamp, is_alarm)
        self.history = deque(maxlen=max_history)

    def update_reading(self, angle_deg, distance_cm, status="OK", valid_count=5):
        with self.lock:
            # Track sweep direction
            if angle_deg > self.current_angle_deg:
                self.sweep_direction = 1
            elif angle_deg < self.current_angle_deg:
                self.sweep_direction = -1

            self.current_angle_deg = angle_deg
            self.current_distance_cm = distance_cm
            self.current_status = status
            self.valid_count = valid_count
            self.packets_received += 1
            self.last_packet_time = time.time()

            # Check if this reading is a valid target
            now = time.time()
            theta_rad = math.radians(angle_deg)
            is_alarm = False

            # Real obstacle detection requires status == "OK" and valid positive distance
            if status == "OK" and distance_cm > 2.0 and distance_cm <= self.security_threshold:
                is_alarm = True
                self.alert_active = True
                self.last_threat_info = (angle_deg, distance_cm, now)
            else:
                # Expire alert if last threat is older than 2 seconds
                if self.last_threat_info and (now - self.last_threat_info[2] > 2.0):
                    self.alert_active = False

            # Add to history only if status is OK and within display range
            if status == "OK" and distance_cm > 2.0 and distance_cm <= self.max_display_range:
                self.history.append((theta_rad, distance_cm, now, is_alarm))

    def set_threshold(self, threshold):
        with self.lock:
            self.security_threshold = threshold

    def snapshot(self):
        with self.lock:
            now = time.time()
            if self.last_threat_info and (now - self.last_threat_info[2] > 2.0):
                self.alert_active = False

            return {
                "angle_deg": self.current_angle_deg,
                "distance_cm": self.current_distance_cm,
                "status": self.current_status,
                "valid_count": self.valid_count,
                "last_diag": self.last_diag,
                "direction": self.sweep_direction,
                "threshold": self.security_threshold,
                "connection": self.connection_info,
                "is_connected": self.is_connected,
                "is_demo": self.is_demo,
                "alert": self.alert_active,
                "threat": self.last_threat_info,
                "history": list(self.history),
                "now": now,
            }


# ==============================================================================
# Serial Communication Reader Thread
# ==============================================================================
def serial_worker(port, baudrate, radar_state, stop_event):
    if not SERIAL_AVAILABLE:
        radar_state.connection_info = "pyserial not installed"
        return

    while not stop_event.is_set():
        try:
            radar_state.connection_info = f"Connecting to {port}..."
            with serial.Serial(port, baudrate, timeout=1.0) as ser:
                radar_state.is_connected = True
                radar_state.connection_info = f"Connected: {port} @ {baudrate} baud"
                ser.reset_input_buffer()

                while not stop_event.is_set():
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if not line:
                        continue

                    # Parsing protocol: "RADAR:<angle>,<dist_cm>,<status>,<valid_count>"
                    if line.startswith("RADAR:"):
                        payload = line[6:]
                        parts = payload.split(",")
                        if len(parts) >= 3:
                            try:
                                angle = float(parts[0])
                                dist = float(parts[1])
                                status = parts[2].strip()
                                valid_cnt = int(parts[3]) if len(parts) >= 4 else 5
                                radar_state.update_reading(angle, dist, status, valid_cnt)
                            except ValueError:
                                pass
                    elif line.startswith("DIAG:"):
                        radar_state.last_diag = line
                        if radar_state.show_diag:
                            print(f"[DIAGNOSTIC] {line}")
                    elif line.startswith("SYS:"):
                        if radar_state.show_diag:
                            print(f"[SYSTEM] {line}")

        except serial.SerialException as e:
            radar_state.is_connected = False
            radar_state.connection_info = f"Port error: {e}"
            for _ in range(20):
                if stop_event.is_set():
                    break
                time.sleep(0.1)


# ==============================================================================
# Simulated Demo Generator Thread (Fallback / Testing)
# ==============================================================================
def demo_worker(radar_state, stop_event):
    radar_state.is_connected = True
    radar_state.is_demo = True
    radar_state.connection_info = "DEMO MODE (Simulated Targets)"

    angle = 15
    direction = 1

    # Simulated stationary obstacles
    # Target 1: at 45 deg, 35 cm (Threat if threshold >= 35)
    # Target 2: at 120 deg, 110 cm
    while not stop_event.is_set():
        # Compute distance to simulated targets
        dist = -1.0
        status = "TIMEOUT"

        # Check target 1 around 40-50 degrees
        if 40 <= angle <= 50:
            dist = 35.0 + 2.0 * math.sin(time.time() * 3.0)
            status = "OK"
        # Check target 2 around 115-125 degrees
        elif 115 <= angle <= 125:
            dist = 110.0 + 5.0 * math.cos(time.time() * 2.0)
            status = "OK"

        radar_state.update_reading(angle, dist, status)

        angle += direction
        if angle >= 165:
            angle = 165
            direction = -1
        elif angle <= 15:
            angle = 15
            direction = 1

        time.sleep(0.025)  # 40 steps/sec ~ matching firmware


# ==============================================================================
# Serial Port Enumeration Utility
# ==============================================================================
def get_available_ports():
    if not SERIAL_AVAILABLE:
        return []
    return [p.device for p in serial.tools.list_ports.comports()]


# ==============================================================================
# Radar GUI & Visualization
# ==============================================================================
class RadarDisplay:
    def __init__(self, radar_state, max_range=200.0):
        self.state = radar_state
        self.max_range = max_range

        # Configure Matplotlib dark theme
        plt.style.use('dark_background')
        self.fig = plt.figure(figsize=(10, 8), facecolor='#060a12')
        self.fig.canvas.manager.set_window_title("Ultrasonic Radar Security Detection System")

        # Subplot 1: Semicircular Polar Radar Plot
        # [left, bottom, width, height]
        self.ax = self.fig.add_axes([0.08, 0.22, 0.84, 0.70], polar=True, facecolor='#080e1a')
        
        # Configure semicircular radar bounds: 0 to 180 degrees (0 to pi radians)
        self.ax.set_thetamin(0)
        self.ax.set_thetamax(180)
        self.ax.set_theta_zero_location('E')  # 0 deg = East, 90 deg = North, 180 deg = West
        self.ax.set_theta_direction(1)        # Counterclockwise

        # Radial grid settings
        self.ax.set_ylim(0, self.max_range)
        r_ticks = [50, 100, 150, 200]
        self.ax.set_yticks(r_ticks)
        self.ax.set_yticklabels([f"{r} cm" for r in r_ticks],
                                color='#00ff88', fontsize=8, alpha=0.85)
        self.ax.set_rlabel_position(67.5)  # Offset along clean angular spoke

        # Angular grid lines every 15 degrees
        ticks_deg = np.arange(0, 195, 15)
        self.ax.set_xticks(np.radians(ticks_deg))
        self.ax.set_xticklabels([f"{d}°" for d in ticks_deg], color='#00ffaa', fontsize=9, fontweight='bold')

        # Grid lines color & style
        self.ax.grid(True, color='#00552b', linestyle='-', linewidth=0.8, alpha=0.7)
        self.ax.spines['polar'].set_color('#00ff88')
        self.ax.spines['polar'].set_linewidth(1.5)

        # Plot Elements:
        # 1. Sweep Beam
        self.sweep_line, = self.ax.plot([], [], color='#00ff66', linewidth=2.5, zorder=5, label='Beam')
        self.beam_glow, = self.ax.plot([], [], color='#00ff66', linewidth=6.0, alpha=0.25, zorder=4)

        # 2. Security Perimeter Arc
        init_thresh = self.state.security_threshold
        theta_arc = np.linspace(0, np.pi, 200)
        r_arc = np.full_like(theta_arc, init_thresh)
        self.thresh_line, = self.ax.plot(theta_arc, r_arc, color='#ff3344', linestyle='--', linewidth=1.8,
                                         alpha=0.85, zorder=6, label='Alarm Perimeter')

        # 3. Target Points Scatter (decaying phosphor trail)
        self.target_scatter = self.ax.scatter([], [], s=[], c=[], cmap='autumn', edgecolors='none', zorder=7)

        # 4. Critical Alert Target Marker
        self.alert_marker, = self.ax.plot([], [], 'o', color='#ff0033', markersize=14, markeredgewidth=2,
                                          markeredgecolor='#ffffff', alpha=0.0, zorder=10)

        # HUD Text Displays (Angles, Distance, Security Status)
        self.hud_angle = self.fig.text(0.10, 0.93, "ANGLE: 90°", color='#00ffcc', fontsize=12,
                                       fontweight='bold', family='monospace')
        self.hud_dist = self.fig.text(0.35, 0.93, "DISTANCE: -- cm", color='#00ffcc', fontsize=12,
                                      fontweight='bold', family='monospace')
        self.hud_status = self.fig.text(0.68, 0.93, "SYSTEM: READY", color='#00ff88', fontsize=12,
                                        fontweight='bold', family='monospace')

        # Intrusion Banner
        self.banner_box = self.fig.text(0.50, 0.88, "SECURE: NO TARGETS IN PERIMETER",
                                        color='#00ff88', fontsize=13, fontweight='bold',
                                        ha='center', va='center', family='monospace',
                                        bbox=dict(boxstyle='square,pad=0.3', facecolor='#051a0d',
                                                  edgecolor='#00aa44', linewidth=1.5))

        # Bottom Connection & Telemetry Bar
        self.conn_text = self.fig.text(0.10, 0.03, "STATUS: Initializing...", color='#8899aa',
                                       fontsize=9, family='monospace')

        # Threshold Slider UI Widget
        slider_ax = self.fig.add_axes([0.25, 0.10, 0.50, 0.03], facecolor='#111a28')
        self.slider = Slider(
            ax=slider_ax,
            label='Alarm Threshold (cm): ',
            valmin=10.0,
            valmax=180.0,
            valinit=init_thresh,
            valstep=1.0,
            color='#ff3344',
            initcolor='none'
        )
        self.slider.label.set_color('#ffffff')
        self.slider.label.set_fontsize(9)
        self.slider.valtext.set_color('#ff3344')
        self.slider.valtext.set_fontsize(9)
        self.slider.valtext.set_fontweight('bold')
        self.slider.on_changed(self._on_slider_change)

    def _on_slider_change(self, val):
        self.state.set_threshold(val)
        # Update red threshold arc
        theta_arc = np.linspace(0, np.pi, 200)
        r_arc = np.full_like(theta_arc, val)
        self.thresh_line.set_data(theta_arc, r_arc)

    def update_frame(self, frame_num):
        snap = self.state.snapshot()
        angle_deg = snap["angle_deg"]
        dist_cm = snap["distance_cm"]
        status = snap["status"]
        threshold = snap["threshold"]
        now = snap["now"]

        theta_rad = math.radians(angle_deg)

        # 1. Update Sweep Beam
        beam_r = [0, self.max_range]
        beam_theta = [theta_rad, theta_rad]
        self.sweep_line.set_data(beam_theta, beam_r)
        self.beam_glow.set_data(beam_theta, beam_r)

        # 2. Update Echo History Scatter (Phosphor Persistence)
        history = snap["history"]
        if history:
            thetas = []
            radii = []
            sizes = []
            colors = []

            for h_theta, h_dist, h_time, is_alarm in history:
                age = now - h_time
                if age > 4.0:
                    continue  # Discard old echoes

                # Alpha decays from 1.0 down to 0.0 over 4 seconds
                alpha = max(0.05, 1.0 - (age / 4.0))
                thetas.append(h_theta)
                radii.append(h_dist)
                sizes.append(25 + 40 * alpha)

                # Danger targets are highlighted in red/orange; safe in neon green
                if is_alarm:
                    colors.append((1.0, 0.1, 0.2, alpha))  # Bright red
                else:
                    colors.append((0.0, 1.0, 0.5, alpha * 0.7))  # Cyber green

            if thetas:
                self.target_scatter.set_offsets(np.column_stack([thetas, radii]))
                self.target_scatter.set_sizes(sizes)
                self.target_scatter.set_facecolors(colors)
            else:
                self.target_scatter.set_offsets(np.empty((0, 2)))
        else:
            self.target_scatter.set_offsets(np.empty((0, 2)))

        # 3. Update Alert Threat Marker
        if snap["alert"] and snap["threat"]:
            t_angle, t_dist, t_time = snap["threat"]
            t_rad = math.radians(t_angle)
            # Pulsate marker
            pulse = 0.5 + 0.5 * math.sin(now * 12.0)
            self.alert_marker.set_data([t_rad], [t_dist])
            self.alert_marker.set_alpha(0.85 + 0.15 * pulse)
            self.alert_marker.set_markersize(12 + 6 * pulse)
        else:
            self.alert_marker.set_alpha(0.0)

        # 4. Update HUD Text
        dir_symbol = ">>>" if snap["direction"] > 0 else "<<<"
        self.hud_angle.set_text(f"BEARING: {int(angle_deg):3d}° {dir_symbol}")

        if dist_cm > 0:
            self.hud_dist.set_text(f"RANGE: {dist_cm:5.1f} cm")
            if dist_cm <= threshold:
                self.hud_dist.set_color('#ff3344')
            else:
                self.hud_dist.set_color('#00ffcc')
        else:
            self.hud_dist.set_text(f"RANGE: {status}")
            self.hud_dist.set_color('#8899aa')

        # 5. Update Security Alert Banner
        if snap["alert"]:
            t_angle, t_dist, _ = snap["threat"] if snap["threat"] else (angle_deg, dist_cm, 0)
            self.banner_box.set_text(f"[!] INTRUSION ALERT: TARGET AT {int(t_angle)}° | {t_dist:.1f} cm [!]")
            self.banner_box.set_color('#ffffff')
            self.banner_box.set_bbox(dict(boxstyle='square,pad=0.3', facecolor='#800a12',
                                          edgecolor='#ff2233', linewidth=2.0))
        else:
            self.banner_box.set_text("SECURE: NO TARGETS IN PERIMETER")
            self.banner_box.set_color('#00ff88')
            self.banner_box.set_bbox(dict(boxstyle='square,pad=0.3', facecolor='#051a0d',
                                          edgecolor='#00aa44', linewidth=1.5))

        # 6. Update Connection Status Bar
        mode_prefix = "[DEMO]" if snap["is_demo"] else "[SERIAL]"
        self.conn_text.set_text(
            f"{mode_prefix} {snap['connection']} | Threshold: {int(threshold)} cm | "
            f"Angle: {int(angle_deg)}°"
        )

        return (self.sweep_line, self.beam_glow, self.thresh_line,
                self.target_scatter, self.alert_marker, self.hud_angle,
                self.hud_dist, self.hud_status, self.banner_box, self.conn_text)


# ==============================================================================
# Interactive Sensor Calibration Utility
# ==============================================================================
def run_calibration(port, baudrate=115200):
    if not SERIAL_AVAILABLE:
        print("[!] Error: pyserial is required to run hardware calibration.")
        return

    print("\n" + "=" * 70)
    print("ESP8266 HC-SR04 ULTRASONIC SENSOR CALIBRATION PROCEDURE")
    print("=" * 70)
    print(f"[*] Connecting to ESP8266 on {port} @ {baudrate} baud...")

    try:
        with serial.Serial(port, baudrate, timeout=2.0) as ser:
            time.sleep(1.5)  # Allow ESP8266 boot/reset cycle to settle
            ser.reset_input_buffer()

            # Command servo to center (90°) and pause sweep
            print("[*] Halting sweep and centering servo horn to 90°...")
            ser.write(b"STOP\n")
            time.sleep(0.1)
            ser.write(b"GOTO:90\n")
            time.sleep(0.5)

            # Flush serial buffer
            ser.reset_input_buffer()

            test_distances = [20.0, 50.0, 100.0]
            results = []

            print("\nSetup Instructions:")
            print("  1. Place a large, flat, rigid obstacle (e.g. hardcover book, box) directly")
            print("     in front of the HC-SR04 transducers at the specified distance.")
            print("  2. Ensure the target surface is strictly perpendicular to the sensor bore.")
            print("  3. Keep cables and the servo horn out of the 15° ultrasonic beam cone.\n")

            for target in test_distances:
                input(f">> Step: Place target at EXACTLY {int(target)} cm. Press [ENTER] to measure...")
                
                shot_medians = []
                print(f"[*] Triggering 5-sample median bursts for {int(target)} cm reference:")

                for shot in range(3):
                    ser.reset_input_buffer()
                    ser.write(b"MEASURE\n")
                    time.sleep(0.2)

                    # Read response lines
                    diag_line = None
                    radar_dist = None
                    t_start = time.time()

                    while time.time() - t_start < 1.5:
                        raw = ser.readline().decode('utf-8', errors='ignore').strip()
                        if raw.startswith("RADAR:"):
                            p = raw[6:].split(",")
                            if len(p) >= 3 and p[2] == "OK":
                                try:
                                    radar_dist = float(p[1])
                                except ValueError:
                                    pass
                        elif raw.startswith("DIAG:"):
                            diag_line = raw

                        if diag_line and radar_dist is not None:
                            break

                    if radar_dist is not None and radar_dist > 0:
                        shot_medians.append(radar_dist)
                        print(f"    Shot {shot + 1}: {radar_dist:5.1f} cm | {diag_line}")
                    else:
                        print(f"    Shot {shot + 1}: FAILED / TIMEOUT ({diag_line})")

                if shot_medians:
                    shot_medians.sort()
                    overall_median = shot_medians[len(shot_medians) // 2]
                    err = overall_median - target
                    err_pct = (err / target) * 100.0
                    results.append((target, overall_median, err, err_pct))
                else:
                    results.append((target, None, None, None))

            # Resume normal scanning
            ser.write(b"RESUME\n")

            # Print Summary Report
            print("\n" + "=" * 70)
            print("CALIBRATION BENCHMARK RESULTS")
            print("=" * 70)
            print(f"{'Target Distance':<18} | {'Measured Median':<18} | {'Error (cm)':<12} | {'Error (%)':<10}")
            print("-" * 70)

            for target, measured, err, err_pct in results:
                if measured is not None:
                    sign = "+" if err >= 0 else ""
                    print(f"{target:6.1f} cm          | {measured:6.1f} cm          | {sign}{err:5.2f} cm    | {sign}{err_pct:5.2f}%")
                else:
                    print(f"{target:6.1f} cm          | {'TIMEOUT / INVALID':<18} | {'N/A':<12} | {'N/A':<10}")

            print("-" * 70)

            # Diagnostic guidance
            print("\nDiagnostic Assessment:")
            all_valid = all(r[1] is not None for r in results)
            if all_valid:
                max_abs_err = max(abs(r[2]) for r in results)
                if max_abs_err <= 1.5:
                    print("[✓] PASS: Sensor accuracy is within ±1.5 cm across 20 cm - 100 cm range.")
                    print("    Median filtering and settling intervals are effectively eliminating noise.")
                elif max_abs_err <= 3.5:
                    print("[!] ACCEPTABLE: Minor systematic offset observed.")
                    print("    Can be refined by temperature speed-of-sound adjustment in main.cpp.")
                else:
                    print("[!] HIGH ERROR DETECTED: Check target reflectivity or wiring.")
            else:
                print("[!] HARDWARE / TIMEOUT DETECTED:")
                print("    - Verify HC-SR04 VCC is connected to a true 5.0V source.")
                print("    - Confirm 1kΩ / 2kΩ voltage divider is securely connected between ECHO and D6.")
                print("    - Verify SG90 power is separated from sensor 5V rail to prevent voltage sag.")
            print("=" * 70 + "\n")

    except serial.SerialException as e:
        print(f"[!] Serial Communication Error: {e}")


# ==============================================================================
# Main Entry Point & CLI
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description="ESP8266 Ultrasonic Radar Security Detection System - PC Monitor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python pc_radar.py --list                 # Enumerate detected serial COM ports
  python pc_radar.py --port COM3            # Connect directly to ESP8266 on COM3
  python pc_radar.py --port COM3 --calibrate# Run interactive 20/50/100 cm calibration procedure
  python pc_radar.py --port COM3 --diag     # Display real-time raw sample telemetry
  python pc_radar.py --demo                 # Launch live simulation demo without hardware
        """
    )
    parser.add_argument("-p", "--port", type=str, default=None,
                        help="Serial COM port (e.g. COM3, COM4, /dev/ttyUSB0). If omitted, auto-selects or launches demo.")
    parser.add_argument("-b", "--baud", type=int, default=115200,
                        help="Serial baud rate (default: 115200, matching firmware).")
    parser.add_argument("-t", "--threshold", type=float, default=60.0,
                        help="Security alert threshold in cm (default: 60.0 cm).")
    parser.add_argument("-m", "--max-range", type=float, default=200.0,
                        help="Radar display radius range in cm (default: 200.0 cm).")
    parser.add_argument("--demo", action="store_true",
                        help="Run in simulated demo mode with synthetic targets (no hardware needed).")
    parser.add_argument("--diag", action="store_true",
                        help="Print diagnostic raw sample comparisons to console.")
    parser.add_argument("--calibrate", action="store_true",
                        help="Run interactive 20cm/50cm/100cm hardware calibration test procedure.")
    parser.add_argument("-l", "--list", action="store_true",
                        help="List available serial COM ports and exit.")

    args = parser.parse_args()

    # List ports request
    if args.list:
        print("\n--- Available Serial Ports ---")
        ports = get_available_ports()
        if not ports:
            print("No serial COM ports detected on this system.")
        else:
            for p in ports:
                print(f"  * {p}")
        print("------------------------------\n")
        return

    # Calibration mode request
    if args.calibrate:
        target_port = args.port
        if not target_port:
            available = get_available_ports()
            if len(available) == 1:
                target_port = available[0]
            else:
                print("[!] Please specify --port (e.g. python pc_radar.py --port COM3 --calibrate)")
                return
        run_calibration(target_port, args.baud)
        return

    radar_state = RadarState(default_threshold=args.threshold, max_range=args.max_range, show_diag=args.diag)
    stop_event = threading.Event()

    # Determine connection mode
    use_demo = args.demo
    target_port = args.port

    if not use_demo:
        available = get_available_ports()
        if target_port is None:
            if len(available) == 1:
                target_port = available[0]
                print(f"[*] Auto-detected single serial port: {target_port}")
            elif len(available) > 1:
                print("\nMultiple serial ports detected:")
                for idx, p in enumerate(available, 1):
                    print(f"  [{idx}] {p}")
                print("  [D] Launch Simulated Demo Mode")
                choice = input("Select port number or 'D' for Demo: ").strip().upper()
                if choice == 'D':
                    use_demo = True
                else:
                    try:
                        idx = int(choice) - 1
                        if 0 <= idx < len(available):
                            target_port = available[idx]
                        else:
                            print("[!] Invalid selection. Launching Demo mode.")
                            use_demo = True
                    except ValueError:
                        print("[!] Invalid input. Launching Demo mode.")
                        use_demo = True
            else:
                print("[!] No active serial COM ports detected.")
                print("[*] Launching in Simulated DEMO mode so you can view radar visualization.")
                print("    (Connect ESP8266 and specify '--port COMx' when ready)")
                use_demo = True

    # Launch background communication or simulation thread
    if use_demo:
        worker_thread = threading.Thread(target=demo_worker, args=(radar_state, stop_event), daemon=True)
    else:
        worker_thread = threading.Thread(target=serial_worker,
                                         args=(target_port, args.baud, radar_state, stop_event),
                                         daemon=True)

    worker_thread.start()

    # Initialize and display GUI
    gui = RadarDisplay(radar_state, max_range=args.max_range)
    anim = FuncAnimation(gui.fig, gui.update_frame, interval=30, blit=False, cache_frame_data=False)

    try:
        plt.show()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        worker_thread.join(timeout=1.0)


if __name__ == "__main__":
    main()
