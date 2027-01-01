# FlightScnr HDMI receiver

Adapted from [FlightScnr Pi by Yash Mulgaonkar](https://github.com/yashmulgaonkar/FlightScnr_Pi),
CC BY-NC-SA 4.0. For hobby use only. Never use for navigation or safety decisions.

The HDMI service starts the original FlightScnr application and web portal.
The sidebar opens the native weather forecast and digital clock, analog and
night faces, Flieger, moon, flight board, ISS, tracking, About and Settings.
Drag with the left mouse button to use the original swipe gestures.
In Settings, turn the mouse wheel to scroll the current list. One more
notch at the bottom or top moves to the next or previous settings page.
A picker stays on its own list. On either map the wheel changes the zoom.

Choose Radar for the native interactive display with a rectangular basemap
and a horizontal row of weather, time and audio controls. On wide displays
the map extends beyond the central sweep area. Choose Local map for the
rectangular dump1090-fa view. That map targets two frames per second and
reads positions once per second. It uses its own zoom and map style. The native radar uses
the original provider and layer settings. The two views can show different
traffic. Neither reads raw FLARM packets.

Both views use the original radar's horizontal weather, clock and audio bar.
The local view alone adds a straight status strip along the bottom. A dash
means the value is unavailable. The display reads data without claiming the
radio or adjusting the receiver's gain, bandwidth or sampling rate.

* **Pi / SDR** — the first temperature comes from the Pi's thermal zone.
  CPU is aggregate busy time across cores. An SDR temperature requires a
  separate sensor. Set `SDR_TEMP_MILLIDEGREES_PATH` only for a sensor
  measuring the dongle, with an integer reading in millidegrees Celsius.
* **ADS-B** — messages per second from changes in dump1090's cumulative
  message count between two fresh samples. Includes decoded Mode S traffic.
  The rate resets on counter rollback and is hidden when the feed is stale.
* **GPS** — local gpsd, visible and used satellites, fix mode and age of
  the receiver timestamp. A timestamp older than 15 s is marked stale.
  No position is stored. Configured map coordinates cannot supply a GPS fix.
* **Internal voltages** — VC4 core, SDRAM core, memory input/output and
  physical interface (PHY), from [vcgencmd](https://www.raspberrypi.com/documentation/computers/os.html#vcgencmd).
  None measures the USB input. The Pi 3 supplies under-voltage flags for
  the current sample and since boot, not a numeric 5 V input reading.
* Sampling runs off the drawing thread. The local view targets one frame
  per second at 75 °C or above, or on active firmware warnings. This is a
  display policy, not a hardware safety limit. Idle blanking suspends the
  regular animation loop. Radio services keep their own schedules.

The portal listens on port 8099 on all interfaces. Use it on a trusted LAN.
Provider-specific features still require the appropriate accounts. Audio
and system controls depend on installed programs, devices and permissions.
The desktop service leaves Wi-Fi provisioning to Raspberry Pi OS.

## Raspberry Pi OS Desktop with Wayland and desktop auto-login

Use an existing dump1090-fa installation. Leave the feeds running.
Clone this branch into ~/FlightScnr. Install the system packages and create
a local receiver.env with your map center in decimal degrees (example below).

```sh
sudo apt install python3-pygame python3-pil python3-requests python3-dotenv python3-venv
cd ~/FlightScnr
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
cat > receiver.env <<'ENV'
export HOME_LAT=48.0 HOME_LON=2.0 HDMI_LABEL=HOME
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
The HDMI receiver starts directly on its map without the startup logo or warning
screen. This mode is for display and hobby use, not safety-critical navigation.
Other display profiles retain their own startup behavior.

For a solid black Raspberry Pi desktop behind the HDMI display, create the
user's PCManFM desktop configuration (reconfigure the desktop or log in again
afterwards):

```sh
mkdir -p ~/.config/pcmanfm/default
for n in 0 1; do
    target="$HOME/.config/pcmanfm/default/desktop-items-$n.conf"
    [ -f "$target" ] || cp "/etc/xdg/pcmanfm/default/desktop-items-$n.conf" "$target"
    sed -i -e 's/^wallpaper_mode=.*/wallpaper_mode=color/' \
        -e 's/^desktop_bg=.*/desktop_bg=#000000000000/' "$target"
done
```

The navigation buttons use the same positions and width on every screen. On
Local map the bottom receiver status strip ends at the edge of the map, leaving
the right-hand column clear. The narrower column has less room for traffic rows.
The flight board prefers Lyon Saint-Exupéry and displays locally inferred
movements; it does not provide official flight schedules.

In Local map, use the mouse wheel or + and - to zoom around the configured radar center.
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
