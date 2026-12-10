import codecs
import os
import sys
from contextlib import contextmanager

try:
    import msvcrt
except ImportError:
    msvcrt = None
    import select
    import termios
    import tty

WINDOWS_SPECIAL_KEYS = {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT", "I": "PGUP", "Q": "PGDN"}
ESCAPE_SEQUENCES = {"A": "UP", "B": "DOWN", "D": "LEFT", "C": "RIGHT", "5~": "PGUP", "6~": "PGDN"}
NAMED_KEYS = {"\r": "ENTER", "\n": "ENTER", "\x1b": "ESC", "\b": "BACK", "\x7f": "BACK", "\t": "TAB"}
ESCAPE_WAIT_SEC = 0.05

_posix = {"raw": False}


@contextmanager
def raw_keys():
    if msvcrt is not None or not sys.stdin.isatty():
        yield
        return
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    _posix["raw"] = True
    try:
        yield
    finally:
        _posix["raw"] = False
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def _input_waiting(timeout: float) -> bool:
    return bool(select.select([sys.stdin.fileno()], [], [], timeout)[0])


def _read_char() -> str:
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    while True:
        data = os.read(sys.stdin.fileno(), 1)
        if not data:
            raise KeyboardInterrupt
        text = decoder.decode(data)
        if text:
            return text


def _read_escape() -> str:
    if not _input_waiting(ESCAPE_WAIT_SEC):
        return "ESC"
    if _read_char() not in ("[", "O"):
        return ""
    sequence = ""
    while _input_waiting(ESCAPE_WAIT_SEC):
        ch = _read_char()
        sequence += ch
        if ch.isalpha() or ch == "~":
            break
    return ESCAPE_SEQUENCES.get(sequence, "")


def _read_windows_key() -> str:
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):
        return WINDOWS_SPECIAL_KEYS.get(msvcrt.getwch(), "")
    if ch == "\x03":
        raise KeyboardInterrupt
    return NAMED_KEYS.get(ch, ch)


def _read_posix_key() -> str:
    ch = _read_char()
    if ch == "\x1b":
        return _read_escape()
    return NAMED_KEYS.get(ch, ch)


def read_key() -> str:
    if msvcrt is not None:
        return _read_windows_key()
    if _posix["raw"]:
        return _read_posix_key()
    return (input() or "\r")[0]


def key_waiting() -> bool:
    if msvcrt is not None:
        return msvcrt.kbhit()
    return _posix["raw"] and _input_waiting(0)


def normalize_key(k: str) -> str:
    return k.lower() if len(k) == 1 else k
