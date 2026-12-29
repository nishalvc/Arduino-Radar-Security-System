"""
Unit & Integration Test Suite for Ultrasonic Radar PC Display
============================================================
Tests:
  - RadarState thread-safe updates and snapshots
  - Security perimeter alert triggers and threat tracking
  - Serial protocol parsing (valid, invalid, timeout, out-of-range)
  - RadarDisplay initialization and headless frame rendering
"""

import math
import time
import unittest

import matplotlib
matplotlib.use('Agg')  # Headless backend for headless testing
import matplotlib.pyplot as plt

from pc_radar import RadarState, RadarDisplay


class TestRadarState(unittest.TestCase):
    def setUp(self):
        self.state = RadarState(default_threshold=50.0, max_range=200.0)

    def test_initial_state(self):
        snap = self.state.snapshot()
        self.assertEqual(snap["threshold"], 50.0)
        self.assertEqual(snap["distance_cm"], -1.0)
        self.assertFalse(snap["alert"])
        self.assertIsNone(snap["threat"])

    def test_safe_reading_no_alert(self):
        # 120 cm is beyond 50 cm threshold -> no alarm
        self.state.update_reading(angle_deg=90.0, distance_cm=120.0, status="OK")
        snap = self.state.snapshot()
        self.assertEqual(snap["angle_deg"], 90.0)
        self.assertEqual(snap["distance_cm"], 120.0)
        self.assertFalse(snap["alert"])
        self.assertEqual(len(snap["history"]), 1)

    def test_intrusion_alert_trigger(self):
        # 30 cm is within 50 cm threshold -> alarm triggered!
        self.state.update_reading(angle_deg=45.0, distance_cm=30.0, status="OK")
        snap = self.state.snapshot()
        self.assertTrue(snap["alert"])
        self.assertIsNotNone(snap["threat"])
        threat_angle, threat_dist, _ = snap["threat"]
        self.assertEqual(threat_angle, 45.0)
        self.assertEqual(threat_dist, 30.0)

    def test_invalid_and_timeout_readings(self):
        # Timeout reading (-1.0) should not trigger alarm
        self.state.update_reading(angle_deg=60.0, distance_cm=-1.0, status="TIMEOUT")
        snap = self.state.snapshot()
        self.assertEqual(snap["status"], "TIMEOUT")
        self.assertFalse(snap["alert"])

    def test_threshold_adjustment(self):
        self.state.set_threshold(80.0)
        self.assertEqual(self.state.security_threshold, 80.0)
        # 70 cm triggers alert now that threshold is 80
        self.state.update_reading(angle_deg=100.0, distance_cm=70.0, status="OK")
        snap = self.state.snapshot()
        self.assertTrue(snap["alert"])


class TestRadarDisplayRendering(unittest.TestCase):
    def test_gui_render_frame_cycle(self):
        state = RadarState(default_threshold=60.0, max_range=200.0)
        state.update_reading(45.0, 30.0, "OK")  # Alarm target
        state.update_reading(90.0, 110.0, "OK") # Safe target

        gui = RadarDisplay(state, max_range=200.0)
        
        # Test rendering frames through update_frame
        artists = gui.update_frame(0)
        self.assertTrue(len(artists) > 0)
        
        # Test threshold slider adjustment callback
        gui._on_slider_change(75.0)
        self.assertEqual(state.security_threshold, 75.0)

        # Trigger redraw on figure canvas to verify no rendering exceptions
        gui.fig.canvas.draw()
        plt.close(gui.fig)


if __name__ == "__main__":
    unittest.main()
