# SD card (uf2loader)

```
BOOT2040.UF2 / BOOT2350.UF2   # from pelrun/uf2loader — SD root
pico1-apps/PicoCalc_Python.uf2   # Pico 1 / RP2040
pico2-apps/PicoCalc_Python.uf2   # Pico 2 / RP2350
```

```bash
./tools/build_uf2.sh RPI_PICO    # Pico 1
# or: ./tools/build_uf2.sh RPI_PICO2
./tools/pack_sdcard.sh
```

Hold **F1** (or Up / F5) at power-on → select **PicoCalc_Python**.

## If it flashes but never starts

Use a build that **autostarts** from frozen `_boot.py` (current mainline). Old UF2s
omitted `boot.py`/`main.py` from the image, so MicroPython sat on a blank REPL.

Pico 1 + uf2loader also needs the flash filesystem to leave the **top 16KiB** alone
(loader lives there). Current `RPI_PICO` builds set that gap automatically.

**BOOTSEL fallback (no loader):** flash `picocalc_uf2_RPI_PICO.uf2` directly; power-cycle.