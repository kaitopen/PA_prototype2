"""Send a relay pattern number from the Raspberry Pi to the AE-RP2040 over UART.

Usage:
  python3 relay_client.py          # interactive: type a number at the prompt
  python3 relay_client.py 3        # send one number and exit

Requires pyserial: sudo apt install python3-serial
Enable the serial port first: sudo raspi-config -> Interface Options -> Serial Port
  (login shell over serial: No; serial port
    hardware: Yes)
"""

import sys

import serial

PORT = "/dev/ttyAMA0"  # Pi header UART: GPIO14 (pin 8, TX) / GPIO15 (pin 10, RX)
BAUD = 115200


def send(ser, number):
    ser.write("{}\n".format(number).encode())
    return ser.readline().decode(errors="replace").strip()


def main():
    with serial.Serial(PORT, BAUD, timeout=2) as ser:
        if len(sys.argv) > 1:
            print(send(ser, sys.argv[1]))
            return
        print("Enter a pattern number (Ctrl-C to quit).")
        while True:
            text = input("pattern> ").strip()
            if not text:
                continue
            if not text.isdigit():
                print("Please enter a number.")
                continue
            print(send(ser, text) or "No reply from AE-RP2040.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
