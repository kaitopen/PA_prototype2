"""Tkinter GUI on the Raspberry Pi: pick relay pattern 1..5, or return to automatic.

The GUI writes OpenPLC holding register 101 (%QW101). The PLC program in plc/sequence.st
uses that value when it is 1..5, and runs the automatic sequence when it is 0.
plc_bridge.py then forwards the resulting pattern to the AE-RP2040 as before.

Run:  uv run python raspberry_pi/pattern_gui.py
"""

import tkinter as tk

from pymodbus.client import ModbusTcpClient

MODBUS_HOST = "localhost"
MODBUS_PORT = 502
CMD_REGISTER = 100      # %QW100: pattern being sent to the bridge (read only here)
MANUAL_REGISTER = 101   # %QW101: manual selection, 0 = automatic
POLL_MS = 500


class PatternApp:
    def __init__(self, root):
        self.root = root
        self.client = ModbusTcpClient(MODBUS_HOST, port=MODBUS_PORT)
        self.status = tk.StringVar(value="Connecting...")

        root.title("AE-RP2040 pattern")
        tk.Label(root, textvariable=self.status, width=36).pack(padx=10, pady=8)

        buttons = tk.Frame(root)
        buttons.pack(padx=10)
        for number in range(1, 6):
            tk.Button(
                buttons, text=str(number), width=6,
                command=lambda n=number: self.select(n),
            ).pack(side=tk.LEFT, padx=3)

        tk.Button(root, text="Automatic sequence", command=lambda: self.select(0)).pack(pady=8)

        self.poll()

    def ensure_connected(self):
        if not self.client.connected:
            return self.client.connect()
        return True

    def select(self, value):
        try:
            if not self.ensure_connected():
                raise ConnectionError("Modbus connect failed")
            rr = self.client.write_register(MANUAL_REGISTER, value)
            if rr.isError():
                raise ConnectionError(str(rr))
        except Exception as exc:
            self.status.set("Write failed: {}".format(exc))
            return
        self.poll(immediate=True)

    def poll(self, immediate=False):
        try:
            if not self.ensure_connected():
                raise ConnectionError("Modbus connect failed")
            cmd = self.client.read_holding_registers(CMD_REGISTER, count=1)
            manual = self.client.read_holding_registers(MANUAL_REGISTER, count=1)
            if cmd.isError() or manual.isError():
                raise ConnectionError("read error")
            mode = "manual" if manual.registers[0] > 0 else "automatic"
            self.status.set("Sending pattern {}  ({} mode)".format(cmd.registers[0], mode))
        except Exception as exc:
            self.status.set("PLC not reachable: {}".format(exc))
            self.client.close()
        if not immediate:
            self.root.after(POLL_MS, self.poll)


def main():
    root = tk.Tk()
    app = PatternApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.client.close(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
