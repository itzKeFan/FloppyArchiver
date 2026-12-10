import os
import re
import shutil
import time
from pathlib import Path

from .config import MERGE_PREFIX, STAMP_FORMAT, TEMP_SUFFIXES, settings
from .files import discard, file_size, fmt_size, normalize_subdir, prune_empty_dirs, remove_file
from .prompts import ask_new_name, ask_text
from .render import render
from .state import destination_root, last_disk, mark_deleted, merge_notify, session
from .theme import BOLD, DIM, RESET

PART_NAME_RE = re.compile(r"(\d{3,})_(.+)")
LEGACY_PART_RE = re.compile(r"(.+)\.\d{3}")


def reset_session() -> None:
    session.update(active=False, folder=None, phase="scan", parts=[], edit=False, cursor=0, picker=None, pick=0)


def part_file(index: int, name: str) -> Path:
    return session["folder"] / f"{index + 1:03d}_{name}"


def add_part(name: str, path: Path, disk: int | None, counted: bool) -> None:
    session["parts"].append({
        "disk": disk,
        "name": name,
        "orig": name,
        "path": path,
        "size": file_size(path),
        "state": "waiting",
        "counted": counted,
    })


def renumber_parts() -> bool:
    pending = [(p, part_file(i, p["name"])) for i, p in enumerate(session["parts"])]
    pending = [(p, target) for p, target in pending if p["path"] != target]
    moved: dict[Path, Path] = {}
    ok = True
    try:
        staged = []
        for p, target in pending:
            tmp = p["path"].with_name(p["path"].name + ".swap")
            os.replace(p["path"], tmp)
            moved[p["path"]] = tmp
            p["path"] = tmp
            staged.append((p, target))
        for p, target in staged:
            os.replace(p["path"], target)
            moved[p["path"]] = target
            p["path"] = target
    except OSError as exc:
        merge_notify(f"Could not rename the part files: {exc}", "error")
        ok = False
    if moved:
        follow_renames(moved)
    return ok


def follow_renames(moved: dict[Path, Path]) -> None:
    for rec in last_disk["files"]:
        path = rec["path"]
        while path in moved:
            path = moved[path]
        rec["path"] = path


def forget_part(path: Path) -> None:
    session["parts"] = [p for p in session["parts"] if p["path"] != path]


def start_merge() -> None:
    base = destination_root() / f"{MERGE_PREFIX}{time.strftime(STAMP_FORMAT)}"
    folder, n = base, 2
    while folder.exists():
        folder = base.with_name(f"{base.name}_{n}")
        n += 1
    try:
        folder.mkdir(parents=True)
    except OSError as exc:
        merge_notify(f"Could not create the merge folder: {exc}", "error")
        return
    reset_session()
    session.update(active=True, folder=folder)
    merge_notify("")


def abandon_merge() -> None:
    folder = session["folder"]
    count = len(session["parts"])
    reset_session()
    if count == 0:
        prune_empty_dirs(folder, folder.parent)
        merge_notify("Merge mode off.", "info")
    else:
        merge_notify(f"Merge mode off, nothing merged. {count} part(s) kept in {folder.name} - "
                     f"press M, then L to load it.", "info")


def part_files_in(folder: Path) -> list[Path]:
    return [p for p in folder.rglob("*") if p.is_file() and not p.name.endswith(TEMP_SUFFIXES)]


def merge_folders() -> list[tuple[Path, int, int]]:
    try:
        folders = [p for p in destination_root().iterdir()
                   if p.is_dir() and p.name.lower().startswith(MERGE_PREFIX) and p != session["folder"]]
    except OSError:
        return []
    result = []
    for folder in sorted(folders, key=lambda p: p.stat().st_mtime, reverse=True):
        files = part_files_in(folder)
        result.append((folder, len(files), sum(file_size(f) for f in files)))
    return result


def open_picker() -> None:
    if session["parts"]:
        merge_notify("This session already has parts. Press M to leave it (parts are kept), then M, L.", "info")
        return
    folders = merge_folders()
    if not folders:
        merge_notify(f"No merge folders in {destination_root()}.", "info")
        return
    session.update(picker=folders, pick=0)
    merge_notify("")


def load_order(folder: Path, path: Path) -> tuple:
    match = PART_NAME_RE.fullmatch(path.name)
    if match and path.parent == folder:
        return 0, int(match.group(1)), match.group(2).lower()
    return 1, 0, str(path.relative_to(folder)).lower()


def part_name_of(folder: Path, path: Path) -> str:
    match = PART_NAME_RE.fullmatch(path.name)
    if match and path.parent == folder:
        return match.group(2)
    legacy = LEGACY_PART_RE.fullmatch(path.name)
    return legacy.group(1) if legacy else path.name


def load_merge(folder: Path) -> None:
    empty = session["folder"]
    if empty is not None and not session["parts"]:
        prune_empty_dirs(empty, empty.parent)
    reset_session()
    session.update(active=True, folder=folder)
    files = part_files_in(folder)
    for path in sorted(files, key=lambda p: load_order(folder, p)):
        add_part(part_name_of(folder, path), path, disk=None, counted=False)
    renumber_parts()
    for parent in {p.parent for p in files}:
        prune_empty_dirs(parent, folder)
    total = sum(p["size"] for p in session["parts"])
    merge_notify(f"Loaded {folder.name}: {len(session['parts'])} part(s), {fmt_size(total)}.", "ok")


def output_file_problem(base: Path, rel: list[str]) -> str | None:
    final = base.joinpath(*rel)
    blocker = next((d for d in [*reversed(final.parents), final]
                    if base in d.parents and d.is_file() and d != final), None)
    if blocker is not None:
        return f"{blocker.name} is a file, it can't be used as a folder. Choose another name."
    if final.is_dir():
        return (f"There is already a folder named {final.name} in {final.parent} - a file can't have "
                f"the same name. Choose another name, or type {rel[-1]}/{rel[-1]} to put it inside "
                f"that folder.")
    if final.exists() and not settings.overwrite:
        return f"A file named {final.name} already exists in {final.parent}. Choose another name."
    return None


def ask_output_file(base: Path, parts: list[dict]) -> Path | None:
    total = sum(p["size"] for p in parts)
    label = (f"  {BOLD}Merge {len(parts)} part(s) ({fmt_size(total)}) into file{RESET} "
             f"{DIM}(Enter merge, Esc cancel, sub/folder/name allowed){RESET}: ")
    text = parts[0]["name"]
    while True:
        text = ask_text(label, text)
        if text is None:
            return None
        rel = normalize_subdir(text)
        if not rel:
            merge_notify("Type a file name.", "error")
            continue
        problem = output_file_problem(base, rel)
        if problem is None:
            merge_notify("")
            return base.joinpath(*rel)
        merge_notify(problem, "error")
        text = " / ".join(rel)


def join_parts(parts: list[dict], final: Path) -> None:
    tmp = final.with_name(final.name + ".merging")
    try:
        final.parent.mkdir(parents=True, exist_ok=True)
        with tmp.open("wb") as out:
            for part in parts:
                part["state"] = "merging"
                render()
                with part["path"].open("rb") as f_in:
                    shutil.copyfileobj(f_in, out)
                part["state"] = "merged"
                render()
        os.replace(tmp, final)
    except BaseException:
        discard(tmp)
        raise


def finish_merge() -> None:
    parts = session["parts"]
    if not parts:
        merge_notify("No parts to merge yet.", "info")
        return
    folder = session["folder"]
    final = ask_output_file(folder.parent, parts)
    if final is None:
        merge_notify("Merge cancelled - parts kept.", "info")
        return
    session.update(phase="merging", edit=False)
    merge_notify("")
    render()
    try:
        join_parts(parts, final)
    except OSError as exc:
        for part in parts:
            part["state"] = "waiting"
        session.update(phase="scan", cursor=0)
        merge_notify(f"Merge failed: {exc}. Parts kept in {folder.name}.", "error")
        return
    for part in parts:
        discard(part["path"])
    rel = Path(final.name)
    last_disk.update(files=[{"path": final, "rel": rel, "orig": rel, "moved": None, "deleted": False}],
                     label=f"merged {final.name}", counted=False, merge=None,
                     tab=f"{final.stem}_{time.strftime(STAMP_FORMAT)}")
    prune_empty_dirs(folder, folder.parent)
    reset_session()
    merge_notify(f"Merged {len(parts)} part(s) into {final.name} ({fmt_size(file_size(final))}). "
                 f"Merge folder removed.", "ok")


def start_part_edit() -> None:
    if session["parts"]:
        session.update(edit=True, cursor=len(session["parts"]) - 1)
    else:
        merge_notify("No parts to edit yet.", "info")


def swap_part(i: int, j: int) -> None:
    parts = session["parts"]
    if 0 <= j < len(parts):
        parts[i], parts[j] = parts[j], parts[i]
        session["cursor"] = j
        renumber_parts()


def rename_part(i: int) -> None:
    parts = session["parts"]
    part = parts[i]
    taken = {p["name"].lower() for p in parts if p is not part}
    new = ask_new_name(f"part {i + 1}", part["name"], session["folder"], merge_notify)
    if new is None:
        return
    if new.lower() in taken:
        merge_notify(f"Another part is already named {new}.", "error")
        return
    old = part["name"]
    part["name"] = new
    if renumber_parts():
        merge_notify(f"Renamed part {i + 1} to {new}.", "ok")
    else:
        part["name"] = old


def delete_part(i: int) -> None:
    parts = session["parts"]
    part = parts[i]
    if remove_file(part["path"], part["counted"]):
        parts.remove(part)
        mark_deleted(part["path"])
        renumber_parts()
        merge_notify(f"Deleted part {part['name']}.", "ok")
    else:
        merge_notify(f"Could not delete {part['path'].name}.", "error")
    remaining = len(parts)
    session["cursor"] = max(0, min(i, remaining - 1))
    session["edit"] = remaining > 0


def part_edit_key(k: str) -> None:
    parts = session["parts"]
    if not parts:
        session["edit"] = False
        return
    i = min(session["cursor"], len(parts) - 1)
    if k == "UP":
        session["cursor"] = max(0, i - 1)
    elif k == "DOWN":
        session["cursor"] = min(len(parts) - 1, i + 1)
    elif k == "PGUP":
        swap_part(i, i - 1)
    elif k == "PGDN":
        swap_part(i, i + 1)
    elif k == "r":
        rename_part(i)
    elif k == "d":
        delete_part(i)
    elif k in ("e", "ESC"):
        session["edit"] = False


def picker_key(k: str) -> None:
    folders = session["picker"]
    if k == "UP":
        session["pick"] = max(0, session["pick"] - 1)
    elif k == "DOWN":
        session["pick"] = min(len(folders) - 1, session["pick"] + 1)
    elif k == "ENTER":
        load_merge(folders[session["pick"]][0])
    elif k in ("ESC", "l"):
        session.update(picker=None, pick=0)
