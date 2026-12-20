from machine import Pin
import onewire
import ds18x20
import time


class TempSensor:
    """Read one DS18B20 probe on a 1-Wire pin.

    If no probe is found at boot, the object is still created and read_c()
    returns None, so the relay firmware keeps working without the probe.
    """

    def __init__(self, pin_no):
        self._ds = ds18x20.DS18X20(onewire.OneWire(Pin(pin_no)))
        self._rom = None
        try:
            roms = self._ds.scan()
        except Exception:
            roms = []
        if roms:
            self._rom = roms[0]

    @property
    def found(self):
        return self._rom is not None

    def read_c(self):
        """Return the temperature in degrees Celsius, or None on any error."""
        if self._rom is None:
            return None
        try:
            self._ds.convert_temp()
            time.sleep_ms(750)  # 12-bit conversion time
            return self._ds.read_temp(self._rom)
        except Exception:
            return None
