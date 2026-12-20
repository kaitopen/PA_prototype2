# Hardware configuration for the temperature AE-RP2040 (separate board, no relays).
# Edit these values to match the breadboard wiring.

# DS18B20 probe DATA line (1-Wire). Needs a 4.7k pull-up to 3.3V.
# GP6 is free on this board.
TEMP_PIN = 6

# UART link to the Raspberry Pi (replies go out here).
# GP0 = TX (to Pi RXD on GPIO5), GP1 = RX (from Pi TXD on GPIO4), shared GND required.
UART_ID = 0
UART_TX_PIN = 0
UART_RX_PIN = 1
UART_BAUD = 115200
