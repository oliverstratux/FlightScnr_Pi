# SPDX-License-Identifier: CC-BY-NC-SA-4.0
import os
import time
import unittest
from unittest.mock import patch, Mock

from receiver_status import Monitor, gps_report, power


class Receiver(unittest.TestCase):
    def test_voltage(self):
        for bits, flags in [(0, (False, False)), (0x50000, (False, True)),
                            (0x50005, (True, True))]:
            with patch("receiver_status.vc", side_effect=[hex(bits), "1.2000V", "", "1.2V", "1.2250V"]):
                data = power()
                self.assertEqual((data['low'], data['history']), flags)
                self.assertNotIn('sdram_c', data)
                self.assertEqual(data["sdram_p"], 1.225)
        with patch("receiver_status.vc", return_value=""):
            self.assertEqual(power(), {})

    def test_rate(self):
        m = Monitor()
        for stamp, count, expected in [(10, 100, None), (12, 150, 25), (12, 150, 25),
                                       (13, 1, None), (14, 1, 0), (50, 124, None)]:
            m.messages(dict(now=stamp, messages=count))
            self.assertEqual(m.rate, expected)

    def test_fix(self):
        report = gps_report(dict(tpv=[dict(mode=3, device="a", time="2026-01-01T00:00:00Z")],
                                 sky=[dict(device="b", nSat=13),
                                      dict(device="a", satellites=[dict(used=True), dict(used=False)])]))
        self.assertEqual((report['mode'], report['visible'], report['used']), (3, 2, 1))
        self.assertIn("stamp", report)
        self.assertIsNone(gps_report({})["used"])
        self.assertEqual(gps_report({"sky":[{"nSat":0,"uSat":0}]})["visible"], 0)

    @patch.dict(os.environ, {"FLIGHTSCNR_HDMI": "1","SDL_VIDEODRIVER":"dummy"})
    def test_bars(self):
        import pygame as pg
        import hdmi
        from display.round_touch import theme, radar_hud, settings
        pg.font.init()
        if not pg.display.get_surface():
            pg.display.init()
            pg.display.set_mode((1,1))
            self.addCleanup(pg.display.quit)
        old = theme.SIZE
        self.addCleanup(theme.set_framebuffer_side, old)
        wx = dict(ready=True, temp=9, unit="C", weather_code=1000, wind_speed=2,
                  wind_direction=90, wind_unit="m/s", aqi=48)
        with patch.object(radar_hud, "_wx_snapshot", return_value=wx), \
             patch.object(settings, "radar_hud_enabled", return_value=True), \
             patch.object(pg.display,"flip"):
            for w,h in [(1280,720),(1280,1024),(1920,1080)]:
                window = pg.Surface((w,h))
                nav = hdmi.Landscape(window)
                theme.set_framebuffer_side(nav.side)
                a = Mock(screen="radar",_session_unlocked=True,_wifi_setup_mode=False,
                         _fatal_error=None,_power_menu_open=False)
                a._alarm_overlay_active.return_value = a._ram_notice_active.return_value = False
                nav.refresh = time.monotonic()+300
                d = nav.dashboard
                d.load_after = None
                d.health = dict(temp=78, cpu=90, low=True, history=True)
                self.assertTrue(nav.paint(a))
                self.assertEqual(d.interval, 1)
                self.assertEqual(nav.layout(True), nav.layout(False, True))
                self.assertEqual(nav.layout(True), nav.layout(False, False))
                self.assertTrue(all(window.get_rect().contains(b) for _, b in nav.layout(True)))
                self.assertTrue(all(b.top > d.hud_rect.bottom for b in d.buttons))
                g = radar_hud._geometry(wx)
                self.assertTrue(g['hdmi'])
                for name in ('wx_icon','temp','wind','aqi','clock','speaker','chime','alert','atc','lofi'):
                    self.assertEqual(g[name+'_c'][1],g['band']//2)
                pos = tuple(round(v*d.hud_rect.width/theme.SIZE) for v in g['speaker_c'])
                pos = (pos[0]+d.hud_rect.left,pos[1])
                self.assertTrue(nav.handle(a,pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=pos)))
                self.assertTrue(radar_hud.volume_popover_open())
                nav.paint(a)
                radar_hud.close_volume_popover()
                d.health = {}
                nav.paint(a)
                self.assertEqual(d.interval,.5)
                nav.local = False
                self.assertFalse(nav.paint(a))
