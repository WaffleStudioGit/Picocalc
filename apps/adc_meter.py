"""Read ADC on GP28 a few times."""
import time
from gpio_hw import Analog

a = Analog(28)
for _ in range(5):
    check_break()
    print(round(a.read_volts(), 3), "V")
    time.sleep(0.2)
