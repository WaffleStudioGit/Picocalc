"""Run PicoCalc boot + shell after MicroPython mounts flash (no VFS boot.py needed)."""


def start():
    # Side-effect import: initializes display/keyboard/SD/dupterm.
    import uf2_boot  # noqa: F401

    import uf2_shell

    uf2_shell.run()
