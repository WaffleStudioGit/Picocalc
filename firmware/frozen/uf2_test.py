"""Tiny on-device asserts for smoke tests."""

_fails = 0
_passes = 0


def reset():
    global _fails, _passes
    _fails = 0
    _passes = 0


def check(cond, msg="check failed"):
    global _fails, _passes
    if cond:
        _passes += 1
        return True
    _fails += 1
    print("FAIL:", msg)
    return False


def equal(a, b, msg=None):
    return check(a == b, msg or ("expected %r got %r" % (b, a)))


def summary():
    print("pass", _passes, "fail", _fails)
    return _fails == 0
