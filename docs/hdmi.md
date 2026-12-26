# FlightScnr HDMI receiver

Adapted from [FlightScnr Pi by Yash Mulgaonkar](https://github.com/yashmulgaonkar/FlightScnr_Pi),
CC BY-NC-SA 4.0. For hobby use only. Never use for navigation or safety decisions.

The HDMI entry point reuses the FlightScnr boot warning, settings, translations,
fonts and dump1090 aircraft parser. Its rectangular renderer runs at 5 fps,
reads local positions once per second and stays on the radar when traffic stops.
The sidebar lists the nearest positioned aircraft, including those outside the map.
No cloud aircraft account, Chromium or SDR access is needed. The round menus,
weather, audio, FLARM and portal are outside this mode.

## Raspberry Pi OS Desktop with Wayland and desktop auto-login

Use an existing dump1090-fa installation. Leave the feeds running.
Clone this branch into ~/FlightScnr. Install the system packages and create
a local receiver.env with your map center in decimal degrees (example below).

```sh
sudo apt install python3-pygame python3-pil python3-requests python3-dotenv
cd ~/FlightScnr
cat > receiver.env <<'ENV'
export HOME_LAT=48.0 HOME_LON=2.0 HDMI_LABEL=HOME HDMI_LANGUAGE=en
export SDL_VIDEODRIVER=wayland
ENV
mkdir -p ~/.config/systemd/user ~/.config/autostart
cp scripts/flightscnr-hdmi.service ~/.config/systemd/user/
cp scripts/flightscnr-hdmi.desktop ~/.config/autostart/
systemctl --user daemon-reload
systemctl --user import-environment WAYLAND_DISPLAY
systemctl --user start flightscnr-hdmi
```

Disable any other full-screen kiosk in desktop autostart. The HDMI window uses
the current desktop mode. Select 1920 x 1080 on a Full HD monitor.
Click the checkbox and ACCEPT on the device to remember the warning.
It remains visible for eight seconds on subsequent starts. Escape exits.

Use the mouse wheel or + and - to zoom around the configured radar center.
Right-click or press 1:1 to restore the starting zoom and clear selection.
Click an aircraft, its label or a traffic row to highlight it and pin its row
to the top. Click again or click empty map space to clear the selection.

Set AIRCRAFT_JSON to override /run/dump1090-fa/aircraft.json. A feed older
than 15 seconds is marked offline. Check the system clock if this persists.
Set MAP_ZOOM to change the initial zoom (default 9). Only visible tiles are
requested from OpenStreetMap and cached locally for seven days. Map requests
reveal the viewed region to the tile provider. Keep attribution visible and
follow the [tile usage policy](https://operations.osmfoundation.org/policies/tiles/).
For distribution at scale use a dedicated tile service.

Check logs with `journalctl --user -u flightscnr-hdmi`.
Run tests from flightscnr with `python3 -m unittest discover -s tests -p test_hdmi.py`.
To revert, move flightscnr-hdmi.desktop out of autostart, stop the user service
and restore the previous kiosk entry.
