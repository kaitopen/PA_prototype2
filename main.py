import time

import config
from machine import UART, Pin
from relay import Relay
from temp_sensor import TempSensor

relays = [Relay(pin, active_low=config.ACTIVE_LOW) for pin in config.RELAY_PINS]
temp = TempSensor(config.TEMP_PIN)

uart = UART(
    config.UART_ID,
    baudrate=config.UART_BAUD,
    tx=Pin(config.UART_TX_PIN),
    rx=Pin(config.UART_RX_PIN),
)


def apply_pattern(number):
    for relay, on in zip(relays, config.PATTERNS[number]):
        if on:
            relay.on()
        else:
            relay.off()


def handle(line):
    text = line.decode("utf-8", "replace").strip()
    if text == "T":
        value = temp.read_c()
        if value is None:
            uart.write("ERR TEMP\n")
        else:
            uart.write("TEMP {:.1f}\n".format(value))
        return
    if not text.isdigit() or int(text) not in config.PATTERNS:
        uart.write("ERR {}\n".format(text))
        return
    number = int(text)
    apply_pattern(number)
    uart.write("OK {}\n".format(number))


def main():
    for relay in relays:
        relay.off()
    if temp.found:
        print("Ready: pattern number or T (temperature) on UART.")
    else:
        print("Ready: no DS18B20 found; T will reply ERR TEMP.")
    while True:
        line = uart.readline()
        if line is None:
            time.sleep_ms(10)
            continue
        handle(line)


try:
    main()
except KeyboardInterrupt:
    # Release all relays so the REPL can be used safely.
    for relay in relays:
        relay.off()
    print("Stopped; all relays OFF.")
