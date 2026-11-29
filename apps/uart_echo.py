# uf2:care dim_ms=120000
"""Echo UART on GP21/GP28 for a few seconds (Ctrl-C to stop)."""
import time
from gpio_hw import uart

ser = uart()
print("echo 5s")
end = time.time() + 5
while time.time() < end:
    check_break()
    n = ser.any()
    if n:
        data = ser.read(n)
        if data:
            ser.write(data)
            print(data)
    time.sleep(0.05)
print("done")
