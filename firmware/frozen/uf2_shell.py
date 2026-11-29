"""PicoCalc UF2 shell: browse / edit / run / tools (burn-in safe)."""

import gc
import os
import sys

try:
    import picocalc
except ImportError:
    picocalc = None

HELP = (
    "help browse tree fav recent edit new run jump status pins "
    "snip i2cscan uartmon watch pinmap care cp mv rm diff sleep "
    "ls cat cd pwd servo high/low crashes quit | Ctrl-C stops run"
)

_FIRMWARE = "PicoCalc UF2"


def _gpio():
    import gpio_hw

    return gpio_hw


def _edit(path, line=None):
    try:
        import session

        session.recent_add(path)
    except ImportError:
        pass
    if not picocalc or not hasattr(picocalc, "edit"):
        print("editor unavailable")
        return
    if line is not None:
        try:
            picocalc.edit(path, line=line)
            return
        except TypeError:
            pass
    picocalc.edit(path)


def _parse_run_args(args):
    """run <file> [--key val | --flag | positional...] → path, argv list."""
    if not args:
        return None, []
    path = args[0]
    argv = [path]
    i = 1
    while i < len(args):
        a = args[i]
        if a.startswith("--") and i + 1 < len(args) and not args[i + 1].startswith("-"):
            argv.append(a)
            argv.append(args[i + 1])
            i += 2
        else:
            argv.append(a)
            i += 1
    return path, argv


def _run_path(path, state, argv=None):
    import errjump

    errjump.clear()
    g = {"__name__": "__main__", "__file__": path, "argv": list(argv or [path])}
    try:
        import sys as _sys

        _sys.argv = list(g["argv"])
    except Exception:
        pass
    try:
        hw = _gpio()
        g.update(
            gpio_hw=hw,
            Servo=hw.Servo,
            GPIO=hw.GPIO,
            Analog=hw.Analog,
            i2c=hw.i2c,
            uart=hw.uart,
        )
    except ImportError:
        pass
    try:
        import softbreak

        g["check_break"] = softbreak.check
        g["softbreak"] = softbreak
    except ImportError:
        softbreak = None
    try:
        import uf2_test

        g["check"] = uf2_test.check
        g["uf2_test"] = uf2_test
    except ImportError:
        pass
    try:
        import tone_hw

        g["tone"] = tone_hw.tone
        g["Tone"] = tone_hw.Tone
    except ImportError:
        pass
    try:
        import csvlog

        g["open_log"] = csvlog.open_log
    except ImportError:
        pass

    try:
        with open(path) as f:
            code = f.read()
    except OSError as e:
        print(e)
        return

    try:
        import care

        care.apply_overrides(care.parse_care_header(code))
    except ImportError:
        care = None

    t0 = None
    try:
        import time

        t0 = time.ticks_ms() if hasattr(time, "ticks_ms") else int(time.time() * 1000)
    except Exception:
        pass

    try:

        def _exec():
            exec(compile(code, path, "exec"), g, g)

        if softbreak:
            softbreak.run_guarded(_exec)
        else:
            _exec()
        ms = None
        if t0 is not None:
            try:
                import time

                t1 = time.ticks_ms() if hasattr(time, "ticks_ms") else int(time.time() * 1000)
                ms = (time.ticks_diff(t1, t0) if hasattr(time, "ticks_diff") else (t1 - t0))
            except Exception:
                ms = None
        try:
            import session

            session.note_run(path, ms)
            session.recent_add(path)
        except ImportError:
            pass
        if ms is not None:
            print("ok", ms, "ms")
        else:
            print("ok")
    except KeyboardInterrupt:
        print("interrupted (Ctrl-C) — use check_break() in tight loops")
    except Exception as e:
        text = errjump.record(e, default_file=path)
        print(text)
        try:
            import crashlog

            crashlog.append(text)
        except ImportError:
            pass
        if errjump.LAST.get("file") and errjump.LAST.get("line"):
            print("jump →", errjump.LAST["file"], "L" + str(errjump.LAST["line"]))
    finally:
        if care:
            try:
                care.clear_overrides()
            except Exception:
                pass


def cmd_browse(path, state):
    path = path or "."
    try:
        names = sorted(
            n for n in os.listdir(path) if n.endswith(".py") or _isdir(path, n)
        )
    except OSError as e:
        print(e)
        return
    if not names:
        print("empty")
        return
    entries = []
    for n in names:
        full = n if path == "." else (path.rstrip("/") + "/" + n)
        entries.append(full)
        mark = "/" if _isdir_path(full) else ""
        print("%2d %s%s" % (len(entries), n, mark))
    try:
        raw = input("browse#> ").strip()
    except (EOFError, KeyboardInterrupt):
        return
    if not raw:
        return
    run = False
    if raw[0] in ("r", "R") and len(raw) > 1:
        run = True
        raw = raw[1:]
    try:
        idx = int(raw)
    except ValueError:
        print("cancel")
        return
    if not 1 <= idx <= len(entries):
        print("bad #")
        return
    target = entries[idx - 1]
    if _isdir_path(target):
        os.chdir(target)
        print(os.getcwd())
        return
    if run:
        _run_path(target, state)
    else:
        _edit(target)


def _isdir(path, name):
    return _isdir_path(name if path == "." else path.rstrip("/") + "/" + name)


def _isdir_path(path):
    try:
        return (os.stat(path)[0] & 0x4000) != 0
    except OSError:
        return False


def cmd_tree(path, depth=2):
    path = path or "."
    depth = int(depth)

    def walk(p, d, prefix=""):
        if d < 0:
            return
        try:
            names = sorted(os.listdir(p))
        except OSError as e:
            print(e)
            return
        for n in names:
            full = n if p == "." else (p.rstrip("/") + "/" + n)
            print(prefix + n + ("/" if _isdir_path(full) else ""))
            if _isdir_path(full) and d > 0:
                walk(full, d - 1, prefix + "  ")

    walk(path, depth)


def cmd_status():
    print(_FIRMWARE)
    gc.collect()
    free = gc.mem_free() if hasattr(gc, "mem_free") else -1
    print("ram_free", free)
    try:
        print("cwd", os.getcwd())
    except OSError:
        pass
    sd_ok = False
    sd_free = None
    try:
        os.listdir("/sd")
        sd_ok = True
        if hasattr(os, "statvfs"):
            try:
                st = os.statvfs("/sd")
                sd_free = st[0] * st[3]
            except OSError:
                pass
    except OSError:
        pass
    print("sd", "mounted" if sd_ok else "no", end="")
    if sd_free is not None:
        print("", sd_free, "free")
    else:
        print()
    kb = getattr(picocalc, "keyboard", None) if picocalc else None
    if kb is not None:
        try:
            print("battery", kb.battery())
        except Exception:
            pass
        try:
            print("backlight", kb.backlight())
        except Exception:
            pass
    try:
        import care

        s = care.settings()
        dim_e, off_e = care.effective_idle_ms()
        print(
            "care dim/off",
            s["dim_ms"],
            s["off_ms"],
            "eff",
            dim_e,
            off_e,
            "shift",
            s["shift_ms"],
            "autosave",
            s["autosave_ms"],
        )
        print(
            "batt_low",
            s["batt_low_mv"],
            "mV →",
            s["batt_low_dim_ms"],
            s["batt_low_off_ms"],
            "theme_ms",
            s["theme_ms"],
        )
    except Exception:
        pass
    try:
        import session

        if session.LAST_RUN_MS is not None:
            print("last_run", session.LAST_RUN_FILE, session.LAST_RUN_MS, "ms")
        rec = session.recent_list()
        if rec:
            print("recent", " | ".join(rec[:5]))
    except Exception:
        pass
    try:
        import errjump

        if errjump.LAST.get("file"):
            print("last_err", errjump.LAST["file"], "L" + str(errjump.LAST["line"]))
    except Exception:
        pass


def cmd_jump():
    import errjump

    f = errjump.LAST.get("file")
    line = errjump.LAST.get("line") or 0
    if not f:
        print("no error")
        return
    print("open", f, "L" + str(line))
    _edit(f, line=line if line else None)


def cmd_fav(args):
    import session

    if not args:
        items = session.fav_list()
        if not items:
            print("empty")
            return
        for i, p in enumerate(items, 1):
            print("%2d %s" % (i, p))
        return
    sub = args[0].lower()
    if sub == "add" and len(args) > 1:
        session.fav_add(args[1])
        print("ok")
    elif sub in ("del", "rm") and len(args) > 1:
        session.fav_del(args[1])
        print("ok")
    elif sub.isdigit():
        items = session.fav_list()
        i = int(sub)
        if 1 <= i <= len(items):
            _edit(items[i - 1])
        else:
            print("bad #")
    else:
        print("fav | fav add <p> | fav del <p> | fav <n>")


def cmd_recent(args):
    import session

    if args and args[0].startswith("~"):
        idx = args[0][1:] or "1"
        p = session.recent_get(idx)
        if not p:
            print("none")
            return
        _edit(p)
        return
    if args and args[0].isdigit():
        p = session.recent_get(args[0])
        if not p:
            print("none")
            return
        _edit(p)
        return
    items = session.recent_list()
    if not items:
        print("empty")
        return
    for i, p in enumerate(items, 1):
        print("%2d %s" % (i, p))


def _confirm_rm(path):
    try:
        ans = input("rm %s? [y/N] " % path).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return ans in ("y", "yes")


def cmd_cp(src, dst):
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    print("ok")


def cmd_mv(src, dst):
    try:
        os.rename(src, dst)
    except OSError:
        cmd_cp(src, dst)
        os.remove(src)
    print("ok")


def cmd_rm(path):
    if not _confirm_rm(path):
        print("cancel")
        return
    os.remove(path)
    print("ok")


def cmd_diff(a, b):
    try:
        with open(a) as f:
            la = f.read().split("\n")
        with open(b) as f:
            lb = f.read().split("\n")
    except OSError as e:
        print(e)
        return
    n = max(len(la), len(lb))
    shown = 0
    for i in range(n):
        xa = la[i] if i < len(la) else ""
        xb = lb[i] if i < len(lb) else ""
        if xa != xb:
            print("%d-" % (i + 1), xa)
            print("%d+" % (i + 1), xb)
            shown += 1
            if shown >= 40:
                print("...")
                break
    if shown == 0:
        print("identical")


def cmd_i2cscan():
    bus = _gpio().i2c()
    addrs = bus.scan()
    print([hex(a) for a in addrs] if addrs else "none")


def cmd_uartmon(seconds=5):
    import time

    try:
        import softbreak
    except ImportError:
        softbreak = None
    secs = float(seconds)
    ser = _gpio().uart()
    print("uartmon", secs, "s — Ctrl-C stop")
    end = time.time() + secs
    if softbreak:
        softbreak.arm()
    try:
        while time.time() < end:
            if softbreak:
                try:
                    softbreak.check()
                except KeyboardInterrupt:
                    break
            n = ser.any()
            if n:
                data = ser.read(n if n > 0 else 64)
                if data:
                    try:
                        print(data.decode(), end="")
                    except Exception:
                        print(data)
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        if softbreak:
            softbreak.disarm()
    print()
    print("done")


def cmd_watch(pin, seconds=3):
    import time

    pin = int(pin)
    secs = float(seconds)
    g = _gpio().GPIO(pin, mode=_gpio().GPIO.IN)
    print("watch GP%d" % pin, secs, "s")
    last = None
    end = time.time() + secs
    while time.time() < end:
        v = g.value()
        if v != last:
            print(v)
            last = v
        time.sleep(0.05)
    print("done")


def cmd_pinmap():
    """One-shot ASCII header map, then done (no sticky UI)."""
    pins = _gpio().list_pins()
    print("header", pins["header"])
    print("recommended", pins["recommended"])
    print("audio", pins["audio"])
    print("reserved", pins["reserved_system"])
    print("  GP2  GP3  GP4  GP5")
    print("  GP21          GP28")
    print("(cleared — one-shot)")


def cmd_sleep_blank():
    """Blank backlight until next key (deep-idle)."""
    try:
        import care

        care.care._backlight(0)
        care.care.blanked = care.care.dimmed = True
        print("sleeping — press key")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass
        care.note_input()
        print("awake")
    except ImportError:
        print("care unavailable")


def cmd_snip(args):
    import snippets

    if not args:
        print(" ".join(snippets.list_snips()))
        return
    name = args[0]
    body = snippets.get(name)
    if not body:
        print("unknown snip")
        return
    path = args[1] if len(args) > 1 else ("apps/snip_%s.py" % name)
    try:
        os.mkdir("apps")
    except OSError:
        pass
    with open(path, "w") as f:
        f.write(body)
    print("wrote", path)
    _edit(path)


def cmd_crashes():
    try:
        import crashlog

        parts = crashlog.tail(3)
    except ImportError:
        print("no crashlog")
        return
    if not parts:
        print("empty")
        return
    for p in parts:
        print("----")
        print(p.strip())


def handle_line(line, state):
    line = (line or "").strip()
    if not line:
        return True
    parts = line.split()
    cmd, args = parts[0].lower(), parts[1:]

    if cmd in ("help", "?"):
        print(HELP)
    elif cmd in ("browse", "files", "fb"):
        cmd_browse(args[0] if args else ".", state)
    elif cmd == "tree":
        cmd_tree(args[0] if args else ".", args[1] if len(args) > 1 else 2)
    elif cmd == "status":
        cmd_status()
    elif cmd == "jump":
        cmd_jump()
    elif cmd == "fav":
        cmd_fav(args)
    elif cmd == "recent":
        cmd_recent(args)
    elif cmd == "pins":
        print(_gpio().list_pins())
    elif cmd == "pinmap":
        cmd_pinmap()
    elif cmd == "i2cscan":
        try:
            cmd_i2cscan()
        except Exception as e:
            print(e)
    elif cmd == "uartmon":
        try:
            cmd_uartmon(args[0] if args else 5)
        except Exception as e:
            print(e)
    elif cmd == "watch":
        if not args:
            print("watch <pin> [secs]")
        else:
            try:
                cmd_watch(args[0], args[1] if len(args) > 1 else 3)
            except Exception as e:
                print(e)
    elif cmd == "care":
        if args and args[0] == "demo":
            import care

            care.demo()
        else:
            import care

            print(care.settings())
    elif cmd == "snip":
        cmd_snip(args)
    elif cmd == "crashes":
        cmd_crashes()
    elif cmd == "sleep":
        cmd_sleep_blank()
    elif cmd == "cp":
        if len(args) < 2:
            print("cp <src> <dst>")
        else:
            try:
                cmd_cp(args[0], args[1])
            except OSError as e:
                print(e)
    elif cmd == "mv":
        if len(args) < 2:
            print("mv <src> <dst>")
        else:
            try:
                cmd_mv(args[0], args[1])
            except OSError as e:
                print(e)
    elif cmd == "rm":
        if not args:
            print("rm <file>")
        else:
            try:
                cmd_rm(args[0])
            except OSError as e:
                print(e)
    elif cmd == "diff":
        if len(args) < 2:
            print("diff <a> <b>")
        else:
            cmd_diff(args[0], args[1])
    elif cmd == "edit":
        # multi-file: edit a.py b.py → open first; rest noted as recent
        if not args:
            _edit("/apps/main.py")
        else:
            for p in args[1:]:
                try:
                    import session

                    session.recent_add(p)
                except ImportError:
                    pass
            _edit(args[0])
            if len(args) > 1:
                print("tabs: Ctrl-W/Ctrl-G next/prev buffer if opened together in editor")
                print("queued", len(args) - 1, "in recent")
    elif cmd == "new":
        path = args[0] if args else "apps/untitled.py"
        try:
            os.mkdir("apps")
        except OSError:
            pass
        try:
            os.stat(path)
        except OSError:
            with open(path, "w") as f:
                f.write("from gpio_hw import Servo\n# s=Servo(21); s.write(90)\n")
        _edit(path)
    elif cmd == "run":
        if not args:
            print("run <file> [args...]")
        else:
            path, argv = _parse_run_args(args)
            _run_path(path, state, argv=argv)
    elif cmd == "ls":
        path = args[0] if args else "."
        try:
            print("\n".join(sorted(os.listdir(path))))
        except OSError as e:
            print(e)
    elif cmd == "cat":
        if not args:
            print("cat <file>")
        else:
            with open(args[0]) as f:
                print(f.read())
    elif cmd == "cd":
        if args:
            try:
                os.chdir(args[0])
            except OSError as e:
                print(e)
        else:
            print("cd <path>")
    elif cmd == "pwd":
        print(os.getcwd())
    elif cmd == "mem":
        cmd_status()
    elif cmd == "servo":
        if len(args) < 2:
            print("servo <pin> <angle>")
        else:
            try:
                s = _gpio().Servo(int(args[0]))
                s.write(float(args[1]))
                state["hold"] = s
                print("ok")
            except Exception as e:
                print(e)
    elif cmd in ("high", "low"):
        if not args:
            print(cmd, "<pin>")
        else:
            try:
                state["hold"] = _gpio().GPIO(
                    int(args[0]), mode=_gpio().GPIO.OUT, value=1 if cmd == "high" else 0
                )
            except Exception as e:
                print(e)
    elif cmd in ("quit", "exit", "repl"):
        return False
    else:
        ns = state.setdefault("ns", {})
        try:
            hw = _gpio()
            ns.setdefault("Servo", hw.Servo)
            ns.setdefault("GPIO", hw.GPIO)
            ns.setdefault("gpio_hw", hw)
            ns.setdefault("i2c", hw.i2c)
            ns.setdefault("uart", hw.uart)
        except ImportError:
            pass
        try:
            r = eval(compile(line, "<uf2>", "eval"), ns, ns)
            if r is not None:
                print(r)
        except SyntaxError:
            try:
                exec(compile(line, "<uf2>", "exec"), ns, ns)
            except Exception as e:
                print(e)
        except NameError:
            print("unknown:", cmd)
        except Exception as e:
            print(e)
    return True


def run():
    try:
        os.mkdir("apps")
    except OSError:
        pass
    print("PicoCalc UF2 — help | status | browse")
    state = {"ns": {}, "hold": None}
    while True:
        try:
            try:
                import care

                care.tick()
            except ImportError:
                pass
            line = input("uf2> ")
            try:
                import care

                care.note_input()
            except ImportError:
                pass
        except (EOFError, KeyboardInterrupt):
            break
        if not handle_line(line, state):
            break
