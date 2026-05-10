# Run on the Pi with the venv: checks the Pi <-> ESP32 UART wiring. Expect: Got: b'PONG\r\n'
import time

import serial

ser = serial.Serial('/dev/serial0', 115200, timeout=2)
time.sleep(1)
ser.write(b'PING\n')
print('Sent PING')
print('Got:', ser.readline())
