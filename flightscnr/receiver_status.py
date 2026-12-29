# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""Read-only, bounded sampling for the HDMI local map. Never opens a radio."""
import json
import math
import os
import socket
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path


def vc(*args):
    try:
        return subprocess.check_output(
            ["vcgencmd", *args], timeout=.6, text=True, stderr=subprocess.DEVNULL
        ).strip().split("=", 1)[1]
    except (OSError, IndexError, subprocess.SubprocessError):
        return ""


def power():
    result = {}
    try:
        bits = int(vc("get_throttled"), 0)
        result.update(low=bool(bits & 1), history=bool(bits & 0x10000),
                      throttled=bool(bits & 4), thermal=bool(bits & 8))
    except ValueError:
        pass
    for name in ("core", "sdram_c", "sdram_i", "sdram_p"):
        try:
            value = float(vc("measure_volts", name).removesuffix("V"))
            if math.isfinite(value) and value > 0:
                result[name] = value
        except ValueError:
            pass
    return result


def cpu_times():
    try:
        ticks = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
        return sum(ticks), sum(ticks[3:5])
    except (OSError, IndexError, ValueError):
        return None


def temperature(path):
    try:
        return int(Path(path).read_text()) / 1000
    except (OSError, ValueError):
        return None


def gps_report(packet):
    """Use only the selected device. Do not retain positions or infer fixes."""
    tpv = next(iter(packet.get("tpv") or [{}]))
    sky = next((v for v in packet.get("sky", []) if not tpv or
                v.get("device") == tpv.get("device")), {})
    sats = sky.get("satellites")
    visible, used = sky.get("nSat"), sky.get("uSat")
    if isinstance(sats, list):
        if visible is None:
            visible = len(sats)
        if used is None and all('used' in sat for sat in sats):
            used = sum(bool(sat['used']) for sat in sats)
    stamp = tpv.get("time") or sky.get("time")
    result = dict(mode=tpv.get("mode"), visible=visible, used=used)
    if stamp:
        try:
            date = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if date.tzinfo:
                result["stamp"] = date.timestamp()
        except ValueError:
            pass
    return result


def gps():
    try:
        with socket.create_connection(("127.0.0.1", 2947), timeout=.5) as conn:
            conn.sendall(b'?WATCH={"enable":true,"json":true};\n?POLL;\n')
            with conn.makefile("rb") as stream:
                for _ in range(24):
                    line = stream.readline(65536)
                    if not line:
                        break
                    packet = json.loads(line)
                    if packet.get("class") == "POLL":
                        return gps_report(packet)
    except (OSError, TypeError, AttributeError, ValueError):
        pass
    return {}


class Monitor:
    def __init__(self):
        self.data = {}
        self.until = 0
        self.worker = None
        self.previous = None
        self.rate = None

    def messages(self, feed):
        # dump1090 cumulative messages divided by elapsed receiver time.
        stamp, total = float(feed["now"]), int(feed["messages"])
        if self.previous:
            old, count = self.previous
            if stamp < old or total < count or stamp - old > 15:
                self.rate = None
            elif stamp > old:
                self.rate = (total - count) / (stamp - old)
        self.previous = stamp, total

    def sample(self):
        self.until = time.monotonic() + 8
        if not self.worker or not self.worker.is_alive():
            self.worker = threading.Thread(target=self._run, daemon=True, name="receiver-health")
            self.worker.start()
        return self.data if time.monotonic() - self.data.get("at", 0) < 15 else {}

    def _run(self):
        last = cpu_times()
        slow = {}
        cycles = 0
        while time.monotonic() < self.until:
            if cycles % 3 == 0:
                slow = dict(power(), **gps())
            current = cpu_times()
            cpu = None
            if last and current and current[0] > last[0]:
                cpu = 100 * (1 - (current[1] - last[1]) / (current[0] - last[0]))
            last = current
            self.data = dict(slow, cpu=cpu, at=time.monotonic(),
                             temp=temperature("/sys/class/thermal/thermal_zone0/temp"),
                             sdr=temperature(os.getenv("SDR_TEMP_MILLIDEGREES_PATH", "")))
            cycles += 1
            time.sleep(3)
