# PicoCalc UF2 — MicroPython UF2 builder
# From repo root:
#   docker build -t picocalc-uf2-build -f firmware/Dockerfile .
#   docker run --rm -e BOARD=RPI_PICO -v "$PWD/firmware/dist:/out" picocalc-uf2-build

FROM ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
    git cmake build-essential gcc-arm-none-eabi \
    libnewlib-arm-none-eabi \
    libstdc++-arm-none-eabi-newlib libstdc++-arm-none-eabi-dev \
    python3 ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# MicroPython v1.25-era commit — stable USB on RP2350 PicoCalc boards
RUN git clone https://github.com/micropython/micropython.git /micropython \
 && cd /micropython && git checkout f187c77da

WORKDIR /micropython
RUN git submodule update --init --depth 1 lib/pico-sdk lib/tinyusb lib/mbedtls lib/micropython-lib \
 && cd lib/pico-sdk && git submodule update --init --depth 1

RUN make -C mpy-cross -j$(nproc)

WORKDIR /micropython/ports/rp2
RUN make BOARD=RPI_PICO submodules \
 && make BOARD=RPI_PICO2 submodules \
 && make BOARD=RPI_PICO2_W submodules || make BOARD=RPI_PICO2 submodules

# Leave top 16KiB free on Pico 1 so pelrun/uf2loader bootloader survives LFS.
# Stock MP uses STORAGE at end of flash (overlaps loader). Pin BASE at 640KiB.
RUN printf '%s\n' \
  '// Board and hardware specific configuration' \
  '#define MICROPY_HW_BOARD_NAME                   "Raspberry Pi Pico"' \
  '#define MICROPY_HW_FLASH_STORAGE_BYTES          (1392 * 1024)' \
  '#define MICROPY_HW_FLASH_STORAGE_BASE           (640 * 1024)' \
  > boards/RPI_PICO/mpconfigboard.h

# Freeze UF2 Python modules. boot.py is also frozen as uf2_boot + hooked from _boot.py
# so BOOTSEL / uf2loader launches without a separate filesystem copy of boot/main.
COPY firmware/frozen /tmp/uf2_frozen
COPY apps /tmp/uf2_apps
RUN for f in /tmp/uf2_frozen/*.py; do \
      base=$(basename "$f"); \
      case "$base" in boot.py|main.py|boot_base.py) ;; *) cp "$f" modules/ ;; esac; \
    done \
 && cp /tmp/uf2_frozen/boot.py modules/uf2_boot.py \
 && printf '%s\n' \
      '' \
      '# PicoCalc UF2: start UI after flash mount (no VFS boot.py required).' \
      'try:' \
      '    import uf2_autostart' \
      '    uf2_autostart.start()' \
      'except Exception as _uf2_e:' \
      '    try:' \
      '        print("uf2_autostart", _uf2_e)' \
      '    except Exception:' \
      '        pass' \
      >> modules/_boot.py \
 && ls modules/gpio_hw.py modules/uf2_shell.py modules/uf2_boot.py modules/uf2_autostart.py modules/_boot.py

COPY firmware/c_modules /uf2_c/c_modules
RUN printf '%s\n' \
  'include(/uf2_c/c_modules/picocalcdisplay/micropython.cmake)' \
  'include(/uf2_c/c_modules/vtterminal/micropython.cmake)' \
  > /uf2_c/micropython.cmake

ENV BOARD=RPI_PICO2
WORKDIR /micropython/ports/rp2
CMD bash -c 'make BOARD=${BOARD} USER_C_MODULES=/uf2_c/micropython.cmake -j$(nproc) \
  && mkdir -p /out/fs/apps \
  && cp build-${BOARD}/firmware.uf2 /out/picocalc_uf2_${BOARD}.uf2 \
  && cp build-${BOARD}/firmware.bin /out/picocalc_uf2_${BOARD}.bin \
  && cp /tmp/uf2_frozen/boot.py /tmp/uf2_frozen/main.py /out/fs/ \
  && cp /tmp/uf2_apps/*.py /out/fs/apps/ \
  && ls -la /out /out/fs /out/fs/apps'
