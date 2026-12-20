"""Bridge: read a pattern number from OpenPLC (Modbus TCP) and send it to the relay AE-RP2040 over UART.

OpenPLC's Modbus slave server must be enabled (default TCP port 502). The PLC program
writes the pattern number to %QW100, which OpenPLC exposes as holding register 100. Values 1..5 are forwarded;
0 and anything else are ignored.

The temperature AE-RP2040 is a separate board on a second Pi UART (TEMP_PORT). Every
TEMP_POLL_S seconds the bridge asks it for the temperature ("T") and logs the reply.
The temperature is report-only. If the temperature port is missing or fails, the
bridge keeps controlling the relays and retries the temperature port later.

Run:  uv run python raspberry_pi/plc_bridge.py
"""

import logging
import time

import serial
from pymodbus.client import ModbusTcpClient

from relay_client import BAUD, PORT

MODBUS_HOST = "localhost"
MODBUS_PORT = 502
REGISTER = 100  # holding register 100 = %QW100 in the PLC program
POLL_S = 0.2
VALID = range(1, 6)

TEMP_PORT = "/dev/ttyAMA2"  # second Pi UART (GPIO4 TXD / GPIO5 RXD), see README
TEMP_BAUD = 115200
TEMP_POLL_S = 5  # how often to ask the temperature board
TEMP_TIMEOUT_S = 0.5  # short, so a silent temperature board cannot stall relay control

log = logging.getLogger("plc_bridge")


def open_serial():
    while True:
        try:
            ser = serial.Serial(PORT, BAUD, timeout=2)
            log.info("Serial open: %s", PORT)
            return ser
        except serial.SerialException as exc:
            log.warning("Serial open failed (%s); retrying in 5 s", exc)
            time.sleep(5)


def try_open_temp_serial():
    """Open the temperature port once. Returns None if it is not available."""
    try:
        ser = serial.Serial(TEMP_PORT, TEMP_BAUD, timeout=TEMP_TIMEOUT_S)
        log.info("Temperature serial open: %s", TEMP_PORT)
        return ser
    except serial.SerialException as exc:
        log.warning("Temperature serial unavailable (%s); will retry", exc)
        return None


def open_modbus():
    while True:
        client = ModbusTcpClient(MODBUS_HOST, port=MODBUS_PORT)
        if client.connect():
            log.info("Modbus connected: %s:%d", MODBUS_HOST, MODBUS_PORT)
            return client
        log.warning("Modbus connect failed; retrying in 5 s")
        client.close()
        time.sleep(5)


def poll_temperature(ser):
    """Ask the temperature board for the temperature and log the reply.

    Returns False if the port failed and must be closed and reopened.
    """
    try:
        ser.write(b"T\n")
        reply = ser.readline().decode(errors="replace").strip()
    except serial.SerialException as exc:
        log.warning("Temperature request failed (%s); reopening", exc)
        return False
    if reply.startswith("TEMP "):
        log.info("Temperature %s C", reply[5:])
    else:
        log.warning("Temperature request: unexpected reply %r", reply)
    return True


def main():
    ser = open_serial()
    temp_ser = try_open_temp_serial()
    modbus = open_modbus()
    last_sent = None
    last_seen = None
    last_temp = 0.0
    while True:
        try:
            rr = modbus.read_holding_registers(REGISTER, count=1)
            if rr.isError():
                raise ConnectionError(str(rr))
            value = rr.registers[0]
        except Exception as exc:
            log.warning("Modbus read failed (%s); reconnecting", exc)
            modbus.close()
            time.sleep(2)
            modbus = open_modbus()
            continue

        if value != last_seen:
            log.info("Register %d = %d", REGISTER, value)
            last_seen = value

        if value != last_sent and value in VALID:
            try:
                ser.write("{}\n".format(value).encode())
                reply = ser.readline().decode(errors="replace").strip()
            except serial.SerialException as exc:
                log.warning("Serial write failed (%s); reopening", exc)
                ser.close()
                ser = open_serial()
                continue
            if reply:
                log.info("Pattern %d -> %s", value, reply)
                last_sent = value
            else:
                log.warning("Pattern %d sent, no reply from AE-RP2040; will retry", value)

        now = time.monotonic()
        if now - last_temp >= TEMP_POLL_S:
            last_temp = now
            if temp_ser is None:
                temp_ser = try_open_temp_serial()
            if temp_ser is not None and not poll_temperature(temp_ser):
                temp_ser.close()
                temp_ser = None

        time.sleep(POLL_S)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        main()
    except KeyboardInterrupt:
        log.info("Stopped.")
