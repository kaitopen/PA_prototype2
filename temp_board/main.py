import time

import config
from machine import UART, Pin
from temp_sensor import TempSensor

temp = TempSensor(config.TEMP_PIN)

uart = UART(
    config.UART_ID,
    baudrate=config.UART_BAUD,
    tx=Pin(config.UART_TX_PIN),
    rx=Pin(config.UART_RX_PIN),
)


def handle(line):
    text = line.decode("utf-8", "replace").strip()
    if text == "T":
        value = temp.read_c()
        if value is None:
            uart.write("ERR TEMP\n")
        else:
            uart.write("TEMP {:.1f}\n".format(value))
        return
    uart.write("ERR {}\n".format(text))


def main():
    if temp.found:
        print("Ready: temperature board, send T.")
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
    print("Stopped.")
