"""Bridge: read a pattern number from OpenPLC (Modbus TCP) and send it to the relay AE-RP2040 over UART.

OpenPLC's Modbus slave server must be enabled (default TCP port 502). The PLC program
writes the pattern number to %QW100, which OpenPLC exposes as holding register 100. Values 1..5 are forwarded;
0 and anything else are ignored.

The temperature AE-RP2040 is a separate board on a second Pi UART (TEMP_PORT). Every
TEMP_POLL_S seconds the bridge asks it for the temperature ("T"), logs the reply and
appends it to data/temperature.csv (read by raspberry_pi/temp_graph.py).
The temperature is report-only. If the temperature port is missing or fails, the
bridge keeps controlling the relays and retries the temperature port later.

Run:  uv run python raspberry_pi/plc_bridge.py
"""

import csv
import logging
import time
from datetime import datetime
from pathlib import Path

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
# The probe needs about 0.75 s to convert, so the reply can take that long.
# Must be longer than that, or the reply arrives late and is read as the next one.
TEMP_TIMEOUT_S = 1.5

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "temperature.csv"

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


def save_temperature(value):
    """Append one reading to data/temperature.csv, writing the header on first use."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not DATA_FILE.exists()
    with DATA_FILE.open("a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp", "temperature_c"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), value])


def parse_temp_reply(reply):
    """Return the temperature from a 'TEMP 23.4' reply, or None.

    A stray byte before the text is ignored, so '\\ufffdTEMP 23.9' still works.
    """
    idx = reply.find("TEMP ")
    if idx < 0:
        return None
    try:
        return float(reply[idx + 5:].split()[0])
    except (ValueError, IndexError):
        return None


def poll_temperature(ser):
    """Ask the temperature board for the temperature, log it and save it.

    Returns False if the port failed and must be closed and reopened.
    """
    try:
        ser.write(b"T\n")
        reply = ser.readline().decode(errors="replace").strip()
    except serial.SerialException as exc:
        log.warning("Temperature request failed (%s); reopening", exc)
        return False
    value = parse_temp_reply(reply)
    if value is None:
        log.warning("Temperature request: unexpected reply %r", reply)
    else:
        log.info("Temperature %.1f C", value)
        save_temperature(value)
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
