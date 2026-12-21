#!/usr/bin/env python3
"""Phone Mode for RunBox - device frames, gestures, simulated sensors."""

import os
from pathlib import Path
from core.config import settings


class PhoneFrame:
    """Phone frame wrapper for testing apps as if on a real phone."""

    # Supported devices
    DEVICES = {
        "iphone": {
            "name": "iPhone",
            "width": 375,
            "height": 812,
            "notch": True,
            "status_bar_height": 47,
            "home_button": False,
        },
        "pixel": {
            "name": "Google Pixel",
            "width": 412,
            "height": 868,
            "notch": False,
            "status_bar_height": 40,
            "home_button": True,
        },
        "samsung": {
            "name": "Samsung Galaxy",
            "width": 360,
            "height": 780,
            "notch": True,
            "status_bar_height": 50,
            "home_button": True,
        },
        "tablet": {
            "name": "Tablet",
            "width": 768,
            "height": 1024,
            "notch": False,
            "status_bar_height": 30,
            "home_button": True,
        },
    }

    def __init__(self, device: str = "iphone", **kwargs):
        """Initialize phone frame.

        Args:
            device: Device name (iphone, pixel, samsung, tablet)
            **kwargs: Additional configuration options
        """
        self.device = device.lower()
        if self.device not in self.DEVICES:
            self.device = "iphone"  # Default to iPhone

        config = self.DEVICES[self.device]
        self.width = config["width"]
        self.height = config["height"]
        self.notch = config["notch"]
        self.status_bar_height = config["status_bar_height"]
        self.home_button = config["home_button"]

        # Gesture mapping
        self.gesture_map = {
            "click": "tap",
            "drag": "swipe_or_scroll",
            "pinch": "pinch_to_zoom",
            "scroll": "scroll",
        }

        # Simulated sensor values
        self.sensors = {
            "gps_latitude": 37.7749,
            "gps_longitude": -122.4194,
            "battery_level": 100,
            "network_type": "4g",
            "push_notifications": False,
        }

        # Device-specific overrides
        if self.device == "pixel":
            self.sensors["gps_latitude"] = 34.0522
            self.sensors["gps_longitude"] = -118.2437
        elif self.device == "samsung":
            self.sensors["gps_latitude"] = 35.6895
            self.sensors["gps_longitude"] = 139.6917

    def apply_frame(self, html_content):
        """Apply phone frame to HTML content.

        Args:
            html_content: Original HTML content

        Returns:
            HTML content with phone frame applied
        """
        device = self.DEVICES[self.device]

        # Create viewport meta tag
        viewport = " <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">"

        # Build style block
        style = (
            "body { "
            "margin: 0; "
            "padding: 0; "
            "background: #fff; "
            "font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif; "
            "}\n"
            ".phone-frame { "
            f"width: {self.width}px; "
            f"height: {self.height}px; "
            "margin: 0 auto; "
            "border: 2px solid #3498db; "
            "border-radius: 8px; "
            "overflow: hidden; "
            "background: #000; "
            "}\n"
            ".status-bar { "
            f"width: 100%; "
            f"height: {self.status_bar_height}px; "
            "background: #212121; "
            "color: #fff; "
            "font-size: 12px; "
            "padding: 2px 4px; "
            "}\n"
            ".notch-indicator { "
            "width: 40px; "
            "height: 4px; "
            "background: #fff; "
            "margin: 2px auto; "
            "}\n"
            ".content { "
            "padding: 20px; "
            "color: #333; "
            "}\n"
            "@media "
            f"only screen and (max-width: {self.width}px) "
            "{ "
            "body { zoom: 0.8; "
            "}"
            "}\n"
        )

        # Build HTML
        html = "<!DOCTYPE html>"
        html += "<html>"
        html += "<head>"
        html += viewport
        html += style
        html += "</head>"
        html += "<body>"
        html += "<div class=\"phone-frame\">"
        html += "<div class=\"status-bar\">"
        html += self._get_status_bar_content()
        html += "</div>\n"

        # Add notch indicator if needed
        if self.notch:
            html += "<div class='notch-indicator'></div>\n"

        html += "<div class=\"content\">"
        html += html_content
        html += "</div>"
        html += "</div>"
        html += "</body>"
        html += "</html>"

        return html

    def _get_status_bar_content(self):
        """Get status bar content based on device.

        Returns:
            Status bar HTML content
        """
        # iPhone shows carrier/time, Pixel shows carrier, etc.
        # Simplified version
        return "RUNBOX TEST"

    def map_gesture(self, gesture):
        """Map gesture to phone interaction.

        Args:
            gesture: Gesture type (click, drag, pinch, scroll)

        Returns:
            Phone interaction type
        """
        return self.gesture_map.get(gesture, "tap")

    def set_sensor(self, sensor, value):
        """Set a simulated sensor value.

        Args:
            sensor: Sensor name (gps, battery, network, push)
            value: Sensor value
        """
        if sensor in self.sensors:
            self.sensors[sensor] = value

    def get_sensor(self, sensor):
        """Get a simulated sensor value.

        Args:
            sensor: Sensor name

        Returns:
            Sensor value
        """
        return self.sensors.get(sensor, 0)


class SensorSimulator:
    """Simulates phone sensors for RunBox Phone Mode."""

    def __init__(self, phone_frame):
        """Initialize sensor simulator.

        Args:
            phone_frame: PhoneFrame instance
        """
        self.phone_frame = phone_frame

    def set_gps(self, latitude, longitude):
        """Set GPS location.

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
        """
        self.phone_frame.set_sensor("gps_latitude", latitude)
        self.phone_frame.set_sensor("gps_longitude", longitude)

    def set_battery(self, percentage):
        """Set battery level.

        Args:
            percentage: Battery percentage (0-100)
        """
        self.phone_frame.set_sensor("battery_level", percentage)

    def set_network(self, network_type):
        """Set network type.

        Args:
            network_type: Network type (3g, 4g, 5g, wifi)
        """
        self.phone_frame.set_sensor("network_type", network_type)

    def toggle_push_notifications(self, enabled):
        """Toggle push notifications.

        Args:
            enabled: Whether push notifications are enabled
        """
        self.phone_frame.set_sensor("push_notifications", enabled)

    def get_sensor(self, sensor):
        """Get a simulated sensor value.

        Args:
            sensor: Sensor name

        Returns:
            Sensor value
        """
        return self.phone_frame.sensors.get(sensor, 0)


# Simple test
if __name__ == "__main__":
    import tempfile
    import shutil

    print("=== Phone Mode Test ===\n")

    # Test different devices
    for device_name in ["iphone", "pixel", "samsung", "tablet"]:
        frame = PhoneFrame(device=device_name)
        html = "<h1>Hello RunBox</h1><p>Testing phone mode</p>"
        framed = frame.apply_frame(html)

        # Extract key dimensions
        has_notch = "notch-indicator" in framed
        print(f"{frame.device.upper()}: {frame.width}x{frame.height}, "
              f"notch={has_notch}, status_bar={frame.status_bar_height}px")

    # Test gesture mapping
    frame = PhoneFrame(device="iphone")
    print(f"\nGesture mapping: click->{frame.map_gesture('click')}, "
          f"drag->{frame.map_gesture('drag')}, pinch->{frame.map_gesture('pinch')}")

    # Test sensor simulation
    simulator = SensorSimulator(frame)
    simulator.set_gps(36.1245, -115.1728)
    simulator.set_battery(85)
    simulator.set_network("5g")
    simulator.toggle_push_notifications(True)

    print(f"GPS lat: {simulator.get_sensor('gps_latitude')}")
    print(f"GPS lng: {simulator.get_sensor('gps_longitude')}")
    print(f"Battery: {simulator.get_sensor('battery_level')}%")
    print(f"Network: {simulator.get_sensor('network_type')}")
    print(f"Push notifications: {simulator.get_sensor('push_notifications')}")

    # Test applying phone frame
    print("\n=== Frame Test ===")
    frame = PhoneFrame(device="iphone")
    html = "<h1>Hello RunBox</h1><p>Testing phone mode</p>"
    framed = frame.apply_frame(html)
    print(f"Frame applied successfully, length: {len(framed)} chars")
    print(f"Contains status bar: {'status-bar' in framed}")
    print(f"Contains content: {'content' in framed}")

    print("\n=== Phone Mode Test Completed ===")
    shutil.rmtree(tempfile.mkdtemp(), ignore_errors=True)