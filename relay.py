from machine import Pin


class Relay:
    """Drive one relay channel through a GPIO pin.

    Starts in the OFF state so the relay does not switch at boot.
    """

    def __init__(self, pin_no, active_low=True):
        self._active_low = active_low
        self._pin = Pin(pin_no, Pin.OUT)
        self._is_on = False
        self.off()

    @property
    def is_on(self):
        return self._is_on

    def on(self):
        self._pin.value(0 if self._active_low else 1)
        self._is_on = True

    def off(self):
        self._pin.value(1 if self._active_low else 0)
        self._is_on = False
