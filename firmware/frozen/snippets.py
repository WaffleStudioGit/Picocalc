"""Tiny editor/shell snippet pack."""

SNIPS = {
    "servo": "from gpio_hw import Servo\ns = Servo(21)\ns.write(90)\n",
    "i2c": "from gpio_hw import i2c\nbus = i2c()\nprint(bus.scan())\n",
    "uart": "from gpio_hw import uart\nser = uart()\nser.write(b'hi\\n')\n",
    "adc": "from gpio_hw import Analog\na = Analog(28)\nprint(a.read_volts())\n",
    "tone": "from tone_hw import tone\nt = tone(26)\nt.note('A4')\n",
    "break": "from softbreak import check as check_break\nwhile True:\n    check_break()\n",
    "csv": "from csvlog import open_log\nlog = open_log('/sd/log.csv', header=['t','v'])\n",
    "care": "# uf2:care dim_ms=120000 off_ms=180000\n",
}


def list_snips():
    return sorted(SNIPS.keys())


def get(name):
    return SNIPS.get(str(name).lower())
