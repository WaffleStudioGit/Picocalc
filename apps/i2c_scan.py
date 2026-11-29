# uf2:care dim_ms=120000
"""Scan I2C on GP4/GP5."""
from gpio_hw import i2c

bus = i2c()
print([hex(a) for a in bus.scan()])
