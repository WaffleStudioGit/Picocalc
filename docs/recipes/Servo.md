---
tags: [picocalc, recipe, servo]
---

# Servo on PicoCalc

## Wiring

- Signal → **GP21** (recommended) or GP28
- Power / GND from header (external 5V for larger servos)

## Snippet

```
snip servo
```

or:

```python
from gpio_hw import Servo
s = Servo(21)
s.write(90)
```

## Shell

```
servo 21 90
```
