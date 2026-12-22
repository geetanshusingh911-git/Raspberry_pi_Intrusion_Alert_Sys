import csv
import tempfile
import unittest
from pathlib import Path
from intrusion_system import Monitor, gray, moved


class Tests(unittest.TestCase):
    def test_alarm(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            m = Monitor(path, quiet=True)
            try:
                for _ in range(2):
                    m.pin.drive_high()
                    self.assertTrue(m.active.wait(1))
                    self.assertTrue(m.buzzer.is_active)
                    m.pin.drive_high()
                    m.pin.drive_low()
                    self.assertTrue(m.sensor.wait_for_no_motion(1))
                    for i in range(100):
                        if not m.active.is_set():
                            break
                        m.stop.wait(.01)
                    self.assertFalse(m.buzzer.is_active)
                m.pin.drive_high()
                self.assertTrue(m.active.wait(1))
            finally:
                m.close()
            self.assertFalse(m.worker.is_alive())
            with path.open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual([r["Event"] for r in rows],
                             ["INTRUSION_DETECTED", "AREA_CLEAR"] * 3)
            self.assertEqual([r["Buzzer_State"] for r in rows], ["ON","OFF"] * 3)

    def test_frames(self):
        try:
            import cv2 as cv
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV optional")
        frame = np.zeros((360,640,3), dtype=np.uint8)
        first = gray(cv, frame)
        self.assertFalse(moved(cv, first, first))
        frame[50:200, 50:200] = 255
        self.assertTrue(moved(cv, first, gray(cv, frame)))


if __name__ == "__main__":
    unittest.main()
