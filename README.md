# Floppy Archiver

A terminal app for archiving a stack of floppy disks to your hard drive, one disk after another. Put a disk in the drive and it is copied right away. A live file grid shows the progress. When it's done, take the disk out and put in the next one.

```
  ______ _                                           _     _
 |  ____| |                           /\            | |   (_)
 | |__  | | ___  _ __  _ __  _   _   /  \   _ __ ___| |__  ___   _____ _ __
 |  __| | |/ _ \| '_ \| '_ \| | | | / /\ \ | '__/ __| '_ \| \ \ / / _ \ '__|
 | |    | | (_) | |_) | |_) | |_| |/ ____ \| | | (__| | | | |\ V /  __/ |
 |_|    |_|\___/| .__/| .__/ \__, /_/    \_\_|  \___|_| |_|_| \_/ \___|_|
                | |   | |     __/ |
                |_|   |_|    |___/
```

## Features

- **Hands-free copying.** The app detects when a disk goes in and copies the whole disk, subfolders included. Then it waits for the next disk.
- **Safe copies.** Each file is written to a temporary `.partial` file and renamed only once the copy is complete. If you pull a disk out halfway, no broken file is left behind.
- **Read errors.** When a file can't be read, you choose to retry it, skip it, or stop reading that disk.
- **Existing files are kept.** A file that is already in the archive is not copied again unless you pass `--overwrite`.
- **Tidy up after each disk.** Delete or move everything copied from the last disk in one go, or edit its files one at a time: rename, move or delete.
- **Merge mode** for split archives. Some files were split across several disks (`KOPIA.ZIP.001`, `.002`, …, or multi-disk installers). Merge mode collects every file read from the disks as an ordered list of parts. You can reorder, rename or delete parts, then join them all into one output file.
- **Sessions you can resume.** Merge parts live in a `merge_HHMM_DDMMYY` folder. You can leave merge mode and load the session later.
- **Cross-platform.** Runs on Windows, Linux and macOS, with no dependencies beyond the Python standard library.

## Requirements

- Python 3.10 or newer
- A floppy drive: a built-in drive or a USB one
- A terminal with ANSI colors and Unicode: Windows Terminal, a modern `conhost`, or any Linux/macOS terminal

## Installation

```bash
git clone https://github.com/ItzKeFan/FloppyArchiver.git
cd FloppyArchiver
pip install .
```

This installs the `floppy-archiver` command. You can also run it without installing:

```bash
python -m floppy_archiver
```

## Usage

```bash
floppy-archiver                                  # default drive and archive folder
floppy-archiver --drive A: --archive D:/FloppyArchive
floppy-archiver -d /media/floppy -a ~/floppies   # Linux
floppy-archiver -d "/Volumes/NO NAME"            # macOS
```

| Option            | Environment variable          | Default                                                                 |
| ----------------- | ----------------------------- | ----------------------------------------------------------------------- |
| `-d`, `--drive`   | `FLOPPY_ARCHIVER_DRIVE`       | `A:\` on Windows, `/media/floppy` on Linux, `/Volumes/NO NAME` on macOS |
| `-a`, `--archive` | `FLOPPY_ARCHIVER_ROOT`        | `FloppyArchive` in your home folder                                     |
| `--overwrite`     | `FLOPPY_ARCHIVER_OVERWRITE=1` | off                                                                     |

On Linux and macOS, `--drive` must be the disk's **mount point**. A disk counts as inserted only while something is mounted there. Desktop environments that auto-mount removable media often use a path with the disk label, such as `/media/<user>/<LABEL>`. For a fixed path, add an `/etc/fstab` entry that mounts the drive at `/media/floppy`.

Press `Ctrl+C` to quit.

## Keys

Keys work while the app waits for a disk. While a disk is being read, only `H` works.

**Always**

| Key | Action                                                                         |
| --- | ------------------------------------------------------------------------------ |
| `H` | Show the help screen                                                           |
| `O` | Change the destination subfolder inside the archive folder                     |
| `M` | Turn merge mode on / off (turning it off keeps the session's folder and parts) |

**Normal mode** (merge mode off)

| Key | Action                                                                                 |
| --- | -------------------------------------------------------------------------------------- |
| `D` | Delete all files copied from the last disk                                             |
| `V` | Move all files copied from the last disk to a folder (`Tab` fills in a suggested name) |
| `E` | Edit the last disk's files one by one                                                  |

**Editing files one by one**

| Key         | Action                                                         |
| ----------- | -------------------------------------------------------------- |
| `↑ ↓ ← →`   | Select a file                                                  |
| `R`         | Rename it (the list shows the new name, then the original one) |
| `M`         | Move it on its own to a folder (the list shows where)          |
| `D`         | Delete it (the list shows it struck through)                   |
| `E` / `Esc` | Done                                                           |

**Merge mode**

| Key | Action                                                               |
| --- | -------------------------------------------------------------------- |
| `F` | Finish: join all parts, in list order, into one file                 |
| `E` | Edit parts                                                           |
| `L` | Load a session from an existing merge folder (before the first disk) |
| `D` | Delete the parts read from the last disk                             |

**Editing parts**

| Key             | Action                        |
| --------------- | ----------------------------- |
| `↑ ↓`           | Select a part                 |
| `PgUp` / `PgDn` | Move it up / down in the list |
| `R`             | Rename it                     |
| `D`             | Delete it                     |
| `E` / `Esc`     | Done                          |

## How merge mode works

1. Press `M`. The app creates a folder named `merge_HHMM_DDMMYY` in the current destination.
2. Insert the disks in order. Every file read is stored in that folder as a numbered part: `001_NAME`, `002_NAME`, …. The number is the part's position in the list.
3. Fix the order if you need to (`E`, then `PgUp`/`PgDn`). Renaming and reordering also rename the part files, so the order survives a restart.
4. Press `F` and enter the output file name. You can use `sub/folder/name` to put it in a subfolder. The parts are joined in order next to the merge folder, and then the parts and the merge folder are removed.

To pause a session, press `M` to leave merge mode; the parts stay on disk. Later, press `M`, then `L`, and choose the folder to continue. Folders from older versions that use `NAME.001`, `NAME.002`, … are also loaded, and their parts are renamed to the numbered format.

## Project structure

```
floppy_archiver/
├── __main__.py     python -m floppy_archiver entry point
├── cli.py          command-line options, terminal setup and teardown
├── app.py          main loop: wait for a disk, read it, wait for removal
├── config.py       settings and tuning constants
├── state.py        shared app state (counters, screen state, last disk, merge session)
├── drive.py        drive detection, scanning a disk, copying a file safely
├── reader.py       reading a whole disk into the archive or the merge session
├── merging.py      merge sessions: parts, ordering, loading, joining
├── last_disk.py    actions on the last disk's files (delete, move, rename)
├── controller.py   key dispatch for every mode
├── render.py       drawing the screen
├── prompts.py      questions and text input at the bottom of the screen
├── help_screen.py  the H help screen
├── keyboard.py     key reading for Windows (msvcrt) and Linux/macOS (termios)
├── terminal.py     ANSI setup and the alternate screen
├── theme.py        colors, logo and status marks
└── files.py        file-size formatting and filesystem helpers
```

## License

Released under the [MIT License](LICENSE).

## Contributing

Issues and pull requests are welcome.
