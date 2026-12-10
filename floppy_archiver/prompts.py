from pathlib import Path
from typing import Callable

from .config import INVALID_PATH_CHARS
from .keyboard import normalize_key, read_key
from .render import render
from .state import ui
from .terminal import write
from .theme import BOLD, DIM, RESET


def ask_key(prompt: str, choices: str | None = None) -> str:
    ui["prompt"] = prompt
    render()
    while True:
        k = normalize_key(read_key())
        if choices is None or k in choices:
            ui["prompt"] = ""
            return k


def ask_text(label: str, initial: str = "", tab_text: str = "") -> str | None:
    buf = list(initial)
    ui["prompt"] = label + initial
    render()
    while True:
        k = read_key()
        if k == "ENTER":
            break
        if k == "ESC":
            ui["prompt"] = ""
            return None
        if k == "BACK":
            if buf:
                buf.pop()
        elif k == "TAB" and tab_text:
            buf.extend(tab_text)
        elif len(k) == 1 and k.isprintable() and k not in INVALID_PATH_CHARS:
            buf.append(k)
        write(f"\r\033[K{label}{''.join(buf)}")
    ui["prompt"] = ""
    return "".join(buf)


def ask_new_name(what: str, current: str, folder: Path, on_error: Callable[..., None]) -> str | None:
    label = f"  {BOLD}Rename {what} to{RESET} {DIM}(Enter rename, Esc cancel){RESET}: "
    text = current
    while True:
        text = ask_text(label, text)
        if text is None:
            return None
        text = text.strip().rstrip(".")
        if text == current:
            return None
        if not text:
            on_error("Type a file name.", "error")
        elif "/" in text or "\\" in text:
            on_error("A name can't contain / or \\. Use move to put the file in another folder.", "error")
        elif (folder / text).exists() and text.lower() != current.lower():
            on_error(f"There is already a {text} in {folder}. Choose another name.", "error")
        else:
            on_error("")
            return text
