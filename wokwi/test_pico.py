"""Run unmodified main.py with stub pins, a temporary CSV and a scripted clock."""
import csv
import os
import runpy
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

pins = {}
tones = []
levels = []


class Pin:
    IN, OUT, PULL_DOWN, IRQ_RISING, IRQ_FALLING = range(1,6)

    def __init__(self, number, *args, value=0):
        pins[number] = self
        self.state = value

    def irq(self, handler, trigger=None):
        self.callback = handler

    def value(self, new=None):
        if new is not None:
            self.state = new
            levels.append(new)
        return self.state

    def off(self):
        self.value(0)


class PWM:
    def __init__(self, pin):
        assert pin is pins[15]

    def freq(self, hz):
        assert hz == 1200

    def duty_u16(self, duty):
        tones.append(duty)

    def deinit(self):
        pass


sequence = iter([1, 0, 1, 0])


def step(ms):
    pin = pins[16]
    pin.state = next(sequence)
    pin.callback(pin)


source = Path(__file__).resolve().with_name("main.py")
start = Path.cwd()
with tempfile.TemporaryDirectory() as folder:
    os.chdir(folder)
    try:
        with patch.dict(sys.modules, machine=SimpleNamespace(Pin=Pin, PWM=PWM)),              patch.object(time, "sleep_ms", step, create=True),              patch.object(time, "ticks_ms", lambda: int(time.monotonic()*1000), create=True):
            try:
                runpy.run_path(str(source))
            except StopIteration:
                pass
        with open("intrusion_log.csv") as file:
            assert [r["Event"] for r in csv.DictReader(file)] == [
                "INTRUSION_DETECTED", "AREA_CLEAR"] * 2
        assert tones == [0, 32768, 0, 32768, 0, 0]
        assert levels == [1, 0, 1, 0, 0]
        print("Pico logic check passed")
    finally:
        os.chdir(start)
