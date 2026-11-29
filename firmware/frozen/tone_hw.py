"""Simple tone / MIDI-ish helper on audio pins (GP26/27). Opt-in allow_audio."""

_NOTE_HZ = {
    "C4": 262,
    "D4": 294,
    "E4": 330,
    "F4": 349,
    "G4": 392,
    "A4": 440,
    "B4": 494,
    "C5": 523,
}


class Tone:
    def __init__(self, pin=26, allow_audio=True):
        from gpio_hw import SoftPWM

        self._pwm = SoftPWM(pin, freq=440, duty_u16=0, allow_audio=allow_audio)
        self.pin_num = self._pwm.pin_num

    def hz(self, freq, duty_percent=50):
        self._pwm.freq(max(1, int(freq)))
        self._pwm.duty_percent(duty_percent)

    def note(self, name, duty_percent=50):
        f = _NOTE_HZ.get(str(name).upper())
        if f is None:
            raise ValueError("unknown note")
        self.hz(f, duty_percent)

    def midi(self, n, duty_percent=50):
        # MIDI note number → Hz
        freq = int(440.0 * (2.0 ** ((int(n) - 69) / 12.0)))
        self.hz(freq, duty_percent)

    def off(self):
        self._pwm.duty_u16(0)

    def deinit(self):
        self.off()
        self._pwm.deinit()


def tone(pin=26, **kw):
    return Tone(pin, **kw)
