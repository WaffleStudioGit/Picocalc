# PicoCalc UF2

MicroPython UF2 for ClockworkPi PicoCalc: on-device Python editor (syntax highlight), GPIO/servos, Gruvbox + anti burn-in.

## Test (no upload)

```bash
./tools/run_tests.sh
```

## Build → SD launcher

```bash
./tools/build_uf2.sh RPI_PICO2
./tools/pack_sdcard.sh
```

Copy `sdcard/pico1-apps` or `sdcard/pico2-apps` onto the MicroSD (keep `BOOT2040.UF2` / `BOOT2350.UF2` on SD root). Hold **F1** at power-on → **PicoCalc_Python**.

Or BOOTSEL-flash `firmware/dist/picocalc_uf2_*.uf2`.

## On device

```
browse / tree / fav / recent
status                 # about + battery/RAM/SD/care + last_run ms
edit / snip servo | i2cscan | uartmon | watch 21 | pinmap | care demo
run app.py --pin 21    # argv + Ctrl-C soft-break
jump / crashes / sleep
# editor: Ctrl-S · Ctrl-R/F5 · Ctrl-F / n/N · Ctrl-H replace · Ctrl-W tabs
from gpio_hw import Servo, i2c, uart
```

Burn-in (aggressive): dim ~30s, off ~60s, chrome hide, 1-col shift (+ invert), theme rotate, blank screensaver. Battery-low earlier dim. Tune `sdcard/uf2_care.json`. Compile: `/picocalc-uf2-build` or `./tools/build_uf2.sh`.

Credits: [THIRD_PARTY.md](THIRD_PARTY.md).
