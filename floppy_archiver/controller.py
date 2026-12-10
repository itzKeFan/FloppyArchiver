import time

from .config import TOGGLE_DEBOUNCE_SEC
from .files import normalize_subdir
from .help_screen import show_help
from .keyboard import key_waiting, normalize_key, read_key
from .last_disk import file_edit_key, move_last_disk, remove_last_disk, start_file_edit
from .merging import abandon_merge, finish_merge, open_picker, part_edit_key, picker_key, start_merge, start_part_edit
from .prompts import ask_text
from .render import render
from .state import notify, runtime, session, subdir_parts, ui
from .theme import BOLD, DIM, RESET

MERGE_MODE_ACTIONS = {"f": finish_merge, "e": start_part_edit, "l": open_picker, "d": remove_last_disk}
NORMAL_MODE_ACTIONS = {"d": remove_last_disk, "v": move_last_disk, "e": start_file_edit}


def edit_subdir() -> None:
    text = ask_text(f"  {BOLD}Destination subfolder{RESET} {DIM}(Enter save, Esc cancel, empty = none){RESET}: ",
                    " / ".join(subdir_parts))
    if text is not None:
        subdir_parts[:] = normalize_subdir(text)


def toggle_merge() -> bool:
    now = time.monotonic()
    if now - runtime.last_toggle < TOGGLE_DEBOUNCE_SEC:
        return False
    runtime.last_toggle = now
    if session["active"]:
        abandon_merge()
    else:
        start_merge()
    return True


def run_action(actions: dict, k: str) -> bool:
    action = actions.get(k)
    if action is None:
        return False
    action()
    return True


def dispatch(k: str) -> bool:
    if k == "h":
        show_help()
    elif runtime.copying:
        notify(f"Wait until Disk #{ui['disk_num']:03d} is read.", "info")
    elif session["picker"] is not None:
        picker_key(k)
    elif session["edit"]:
        part_edit_key(k)
    elif ui["edit"]:
        file_edit_key(k)
    elif k == "o":
        edit_subdir()
    elif k == "m":
        return toggle_merge()
    elif session["active"]:
        return run_action(MERGE_MODE_ACTIONS, k)
    else:
        return run_action(NORMAL_MODE_ACTIONS, k)
    return True


def handle_keys() -> None:
    while key_waiting():
        if dispatch(normalize_key(read_key())):
            render()
