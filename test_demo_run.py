"""
Automated smoke test for pc_radar.py in demo mode.
Spawns the demo worker and GUI, runs for 2 seconds, and exits cleanly.
"""

import sys
import threading
import time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from pc_radar import RadarState, RadarDisplay, demo_worker

def test_demo_live_cycle():
    print("[*] Starting RadarState and demo_worker thread...")
    state = RadarState(default_threshold=60.0, max_range=200.0)
    stop_event = threading.Event()
    
    worker = threading.Thread(target=demo_worker, args=(state, stop_event), daemon=True)
    worker.start()

    print("[*] Initializing RadarDisplay GUI...")
    gui = RadarDisplay(state, max_range=200.0)

    # Simulate 50 animation frames (~1.5 seconds of live radar sweep)
    for frame in range(50):
        artists = gui.update_frame(frame)
        gui.fig.canvas.draw()
        time.sleep(0.03)

    snap = state.snapshot()
    print(f"[*] Snapshot after 50 frames:")
    print(f"    Packets processed : {state.packets_received}")
    print(f"    Current bearing   : {snap['angle_deg']} deg")
    print(f"    Current distance  : {snap['distance_cm']} cm")
    print(f"    Alert status      : {snap['alert']}")
    print(f"    Echoes in history : {len(snap['history'])}")

    assert state.packets_received > 20, "Expected demo packets to be processed"
    assert len(snap['history']) > 0, "Expected target history to be populated"

    stop_event.set()
    worker.join(timeout=1.0)
    plt.close(gui.fig)
    print("[+] Demo smoke test PASSED successfully!")

if __name__ == "__main__":
    test_demo_live_cycle()
