# Hardware configuration for the AE-RP2040 relay prototype.
# Edit these values to match the breadboard wiring.

# GPIO numbers wired to the relay IN pins, in channel order (relay 1..4).
RELAY_PINS = [2, 3, 4, 5]

# True: relay energises when the GPIO is driven LOW (most 5V relay modules).
# False: relay energises when the GPIO is driven HIGH.
ACTIVE_LOW = False

# DS18B20 temperature probe DATA line (1-Wire). Needs a 4.7k pull-up to 3.3V.
# GP6 is free: relays use GP2..GP5, UART uses GP0/GP1.
TEMP_PIN = 6

# UART link from the Raspberry Pi (commands come in here).
# GP0 = TX (to Pi RX), GP1 = RX (from Pi TX), shared GND required.
UART_ID = 0
UART_TX_PIN = 0
UART_RX_PIN = 1
UART_BAUD = 115200

# Pattern number -> relay states, in channel order (True = ON, False = OFF).
# The Raspberry Pi sends one of these numbers over UART.
PATTERNS = {
    1: (False, False, False, False),  # all OFF
    2: (True, False, False, False),   # relay 1 ON
    3: (False, True, False, False),   # relay 2 ON
    4: (False, False, True, False),   # relay 3 ON
    5: (False, False, False, True),   # relay 4 ON
}
