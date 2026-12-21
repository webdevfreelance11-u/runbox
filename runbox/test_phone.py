#!/usr/bin/env python3
"""Test script for Phone Mode."""
import sys
sys.path.insert(0, r'E:\D\uxui\runbox')

from core.phone_mode import PhoneFrame, SensorSimulator

# Test different devices
print("=== Device Test ===")
for device_name in ["iphone", "pixel", "samsung", "tablet"]:
    frame = PhoneFrame(device=device_name)
    print(f"{frame.device}: {frame.width}x{frame.height}, notch={frame.notch}, status_bar={frame.status_bar_height}")

# Test gesture mapping
print("\n=== Gesture Test ===")
frame = PhoneFrame(device="iphone")
print(f"click -> {frame.map_gesture('click')}")
print(f"drag -> {frame.map_gesture('drag')}")
print(f"pinch -> {frame.map_gesture('pinch')}")
print(f"scroll -> {frame.map_gesture('scroll')}")

# Test sensor simulation
print("\n=== Sensor Test ===")
simulator = SensorSimulator(frame)
simulator.set_gps(36.1245, -115.1728)
simulator.set_battery(85)
simulator.set_network("5g")
simulator.toggle_push_notifications(True)

print(f"Battery: {simulator.get_sensor('battery')}%")
print(f"Network: {simulator.get_sensor('network')}")
print(f"Push notifications: {simulator.get_sensor('push_notifications')}")

# Test applying phone frame
print("\n=== Frame Test ===")
frame = PhoneFrame(device="iphone")
html = "<h1>Hello RunBox</h1><p>Testing phone mode</p>"
framed = frame.apply_frame(html)
print(f"Frame applied successfully, length: {len(framed)} chars")
print(f"Contains status bar: {'status-bar' in framed}")
print(f"Contains content: {'content' in framed}")

print("\n=== Phone Mode Test Completed Successfully ===")