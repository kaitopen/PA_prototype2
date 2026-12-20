# PA_prototype2: AE-RP2040 relay controller (MicroPython)

Four 5V relay channels driven by an AE-RP2040 running MicroPython. A Raspberry Pi sends a pattern number over UART, and the AE-RP2040 sets the relays to that pattern. The board and relay module are on a breadboard.

## Files

- `main.py`: entry point, runs on boot. Waits for pattern numbers (and `T`) on UART and sets the relays.
- `relay.py`: `Relay` class. Wraps one GPIO pin and handles active-low or active-high logic.
- `temp_sensor.py`: `TempSensor` class. Reads a DS18B20 temperature probe on a 1-Wire pin.
- `config.py`: relay pins, active level, UART settings, temperature probe pin, and the pattern table (number to relay states).
- `raspberry_pi/relay_client.py`: script to run on the Raspberry Pi. Sends a pattern number.

## Wiring

Relay module (on the breadboard):

| Item | Connection |
| --- | --- |
| Relay module VCC | AE-RP2040 5V |
| Relay module GND | AE-RP2040 GND |
| Relay IN1..IN4 | GPIO set in `RELAY_PINS` (GP2, GP3, GP4, GP5) |
| LED (with resistor) | AE-RP2040 3.3V. The code does not drive it. |

DROK waterproof DS18B20 temperature probe (report only, does not control relays):

| Probe wire (usual DROK colour) | AE-RP2040 |
| --- | --- |
| Red (VCC) | 3.3V |
| Black (GND) | GND |
| Yellow (DATA) | GP6 (`TEMP_PIN` in `config.py`) |

- Add a 4.7 kΩ pull-up resistor between DATA (GP6) and 3.3V. The 1-Wire line needs it.
- Check the wire colours against the probe's label or datasheet before powering it.

Raspberry Pi to AE-RP2040 (UART):

| Raspberry Pi | AE-RP2040 |
| --- | --- |
| GPIO14 (pin 8, TXD) | GP1 (UART RX) |
| GPIO15 (pin 10, RXD) | GP0 (UART TX) |
| GND (e.g. pin 6) | GND |

Notes:

- Connect the grounds of the Pi and the AE-RP2040. Without a shared ground, the UART signals are unreliable.
- Cross TX and RX: Pi TX goes to RP2040 RX, and RP2040 TX goes to Pi RX.
- Both boards use 3.3V logic. Do not connect the Pi's 5V pin to the AE-RP2040 GPIO pins.
- The relay module is active-low: the relay energises when the GPIO is driven LOW. This is set by `ACTIVE_LOW` in `config.py`.

## Pattern table

Edit `PATTERNS` in `config.py` to change what each number does. Each entry lists the state of relays 1 to 4 (`True` = ON):

| Number | Relay 1 | Relay 2 | Relay 3 | Relay 4 |
| --- | --- | --- | --- | --- |
| 1 | OFF | OFF | OFF | OFF |
| 2 | ON | OFF | OFF | OFF |
| 3 | OFF | ON | OFF | OFF |
| 4 | OFF | OFF | ON | OFF |
| 5 | OFF | OFF | OFF | ON |

## Running on the AE-RP2040

Install MicroPython, then copy the files with `mpremote`:

```sh
mpremote cp config.py relay.py temp_sensor.py main.py :
mpremote reset
```

On boot, `main.py` prints `Ready: pattern number or T (temperature) on UART.` (or `Ready: no DS18B20 found; T will reply ERR TEMP.` if the probe is not detected). It replies `OK <number>` after each valid pattern command, or `ERR <text>` for an unknown one.

Temperature command:

| Sent | Reply |
| --- | --- |
| `T` | `TEMP 23.4` (degrees Celsius, one decimal) |
| `T` with no probe or a failed read | `ERR TEMP` |

The Raspberry Pi bridge sends `T` every 5 seconds and logs `Temperature 23.4 C`.

To test without the Pi, open the console with `mpremote` and check the relays yourself, or send a number from another UART adapter.

## Running on the Raspberry Pi

One-time setup:

```sh
sudo apt install python3-serial
sudo raspi-config   # Interface Options -> Serial Port
                    #   login shell over serial: No
                    #   serial port hardware: Yes
sudo reboot
```

Run the script from the shell:

```sh
python3 raspberry_pi/relay_client.py        # type a number at the prompt, Ctrl-C to quit
python3 raspberry_pi/relay_client.py 3      # send pattern 3 once and exit
```

## OpenPLC integration

The Raspberry Pi runs OpenPLC. A PLC program writes the pattern number to a Modbus holding register, and `raspberry_pi/plc_bridge.py` forwards it to the AE-RP2040 over the same UART link.

Data path: PLC program (`%QW100`) → OpenPLC Modbus slave (holding register 100, TCP 502) → `plc_bridge.py` → UART → AE-RP2040.

### OpenPLC setup (web UI, on the Pi)

1. Settings: enable the Modbus server (port 502) and save.
2. Programs → Upload Program: upload `plc/sequence.st` and compile it.
3. Start PLC. The relays step through patterns 1 to 5, one step per second.
4. Confirm the register mapping on the Modbus page: holding register 100 should match `%QW100`.

### Bridge setup (on the Pi)

```sh
cd ~/Desktop/pa-prototype2
uv sync                                  # installs pyserial and pymodbus into .venv
sudo usermod -aG dialout boringboar      # serial access for the service; log out and back in once
sudo cp raspberry_pi/plc-bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now plc-bridge
```

The service file hardcodes `/home/boringboar/Desktop/pa-prototype2`. Edit it if the repo lives elsewhere.

Useful commands:

```sh
systemctl status plc-bridge             # running or failed
journalctl -u plc-bridge -f             # live log: "Pattern n -> OK n" for each change
sudo systemctl restart plc-bridge
```

Run the bridge by hand instead of as a service (Ctrl-C to stop):

```sh
uv run python raspberry_pi/plc_bridge.py
```

## Pattern GUI on the Pi

`raspberry_pi/pattern_gui.py` is a small window with buttons 1 to 5 and "Automatic sequence". It writes OpenPLC holding register 101 (`%QW101`). The PLC program uses that value when it is 1 to 5, and the bridge forwards the result to the AE-RP2040.

Setup:

1. Re-upload `plc/sequence.st` in OpenPLC, compile it, and start the PLC. The new program adds `%QW101`.
2. Run the GUI on the Pi desktop (needs a display):

```sh
uv run python raspberry_pi/pattern_gui.py
```

The Raspberry Pi OS Python normally includes Tkinter. If the window doesn't open with a "No module named tkinter" error, run `sudo apt install python3-tk` and recreate the venv with `uv sync`.

## Syntax check on the host

This checks syntax only. It does not run MicroPython or the Pi serial port.

```sh
python3 -m py_compile main.py relay.py config.py raspberry_pi/relay_client.py
```
