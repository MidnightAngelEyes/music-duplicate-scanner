import os
import stat
import hashlib
import shutil
import json
import logging
from pathlib import Path
from collections import defaultdict

AUDIO_EXTENSIONS = {'.mp3', '.flac', '.wav', '.m4a', '.ogg', '.wma',
                    '.aac', '.opus', '.aiff', '.ape', '.m4b', '.wv', '.mpc'}

BACKUP_DIR = Path.home() / "MusicDuplicateBackup"
CACHE_FILE = Path.home() / ".music_scanner_cache.json"
LOG_FILE    = Path.home() / "music_scanner.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


# ── Security helpers ─────────────────────────────────────────────────────────

def resolve_safe_path(user_input):
    """
    Resolve a user-supplied path to an absolute, real path.
    Rejects symlinks at the top level and ensures the path exists as a directory.
    Returns a Path or None on failure.
    """
    try:
        p = Path(user_input.strip()).expanduser()
        # Resolve without following symlinks first, then check
        p_abs = p.absolute()
        if p_abs.is_symlink():
            print(f"  [!] Symlink directories are not allowed: {p_abs}")
            logging.warning(f"Rejected symlink path: {p_abs}")
            return None
        real = p_abs.resolve()
        if not real.exists():
            print(f"  [!] Directory not found: {real}")
            return None
        if not real.is_dir():
            print(f"  [!] Not a directory: {real}")
            return None
        return real
    except Exception as e:
        print(f"  [!] Invalid path: {e}")
        return None


def is_safe_file(path):
    """
    Return True only if path is a regular file (not a symlink, device, etc.).
    Prevents symlink-based attacks inside scanned directories.
    """
    try:
        return path.exists() and not path.is_symlink() and path.is_file()
    except Exception:
        return False


def safe_filename(name):
    """Strip path separators and null bytes from a filename component."""
    # Remove null bytes, path separators, and leading dots/spaces
    name = name.replace('\x00', '')
    for ch in ('/', '\\', '..'):
        name = name.replace(ch, '_')
    return name.strip('. ') or '_'


def secure_config_file(filepath):
    """Set config file to owner-read/write only (600) on supported platforms."""
    try:
        os.chmod(filepath, stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        pass  # Windows may not support all chmod modes; fail silently


# ── Hashing ──────────────────────────────────────────────────────────────────

def get_file_hash(filepath, quick=False):
    """Hash a file. quick=True only reads first 64KB for speed."""
    h = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            if quick:
                h.update(f.read(65536))
            else:
                while chunk := f.read(65536):
                    h.update(chunk)
        return h.hexdigest()
    except (OSError, IOError):
        return None


# ── Scanning ─────────────────────────────────────────────────────────────────

def scan_directory(directory):
    """Scan a directory recursively and return all real (non-symlink) audio files."""
    audio_files = []
    for path in directory.rglob('*'):
        if is_safe_file(path) and path.suffix.lower() in AUDIO_EXTENSIONS:
            audio_files.append(path)
    return audio_files


def find_duplicates(files):
    """Group files by full SHA-256 hash to find exact duplicates."""
    print(f"\n  Hashing {len(files)} files...", end='', flush=True)
    hash_groups = defaultdict(list)

    quick_groups = defaultdict(list)
    for f in files:
        qh = get_file_hash(f, quick=True)
        if qh:
            quick_groups[qh].append(f)

    for qh, group in quick_groups.items():
        if len(group) < 2:
            continue
        for f in group:
            fh = get_file_hash(f, quick=False)
            if fh:
                hash_groups[fh].append(f)

    print(" done.")
    return {h: paths for h, paths in hash_groups.items() if len(paths) > 1}


# ── Backup & Delete ──────────────────────────────────────────────────────────

def backup_and_delete(file_path):
    """Move a file to the backup directory."""
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = safe_filename(file_path.name)
        dest = BACKUP_DIR / safe_name
        counter = 1
        stem = Path(safe_name).stem
        suffix = Path(safe_name).suffix
        while dest.exists():
            dest = BACKUP_DIR / f"{stem}_{counter}{suffix}"
            counter += 1
        # Final check: dest must still be inside BACKUP_DIR
        if not str(dest.resolve()).startswith(str(BACKUP_DIR.resolve())):
            logging.error(f"Path traversal blocked for: {file_path}")
            return False
        shutil.move(str(file_path), str(dest))
        logging.info(f"Moved duplicate to backup: {file_path} -> {dest}")
        return True
    except Exception as e:
        logging.error(f"Failed to backup {file_path}: {e}")
        return False


# ── Helpers ──────────────────────────────────────────────────────────────────

def format_size(bytes_val):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_val < 1024:
            return f"{bytes_val:.1f} {unit}"
        bytes_val /= 1024
    return f"{bytes_val:.1f} TB"


# ── Menu functions ────────────────────────────────────────────────────────────

def menu_scan():
    print("\n─────────────────────────────────────")
    print("  SCAN FOR DUPLICATES")
    print("─────────────────────────────────────")
    raw = input("  Enter directory to scan (e.g. C:/Users/you/Music): ").strip()
    if not raw:
        print("  No directory entered.")
        return None

    directory = resolve_safe_path(raw)
    if not directory:
        return None

    print(f"\n  Scanning '{directory}' for audio files...")
    files = scan_directory(directory)
    if not files:
        print("  No audio files found.")
        return None

    print(f"  Found {len(files)} audio files.")
    duplicates = find_duplicates(files)

    if not duplicates:
        print("\n  ✓ No duplicates found! Your library is clean.")
        return None

    total_wasted = 0
    print(f"\n  Found {len(duplicates)} duplicate group(s):\n")
    for i, (hash_val, paths) in enumerate(duplicates.items(), 1):
        sizes = [p.stat().st_size for p in paths if p.exists()]
        wasted = sum(sizes[1:])
        total_wasted += wasted
        print(f"  Group {i}: {len(paths)} copies  (wasting {format_size(wasted)})")
        for j, p in enumerate(paths):
            tag = "  KEEP  " if j == 0 else "  DUP   "
            size = format_size(p.stat().st_size) if p.exists() else "?"
            print(f"    [{tag}] {p}  ({size})")

    print(f"\n  Total space wasted by duplicates: {format_size(total_wasted)}")
    return duplicates


def menu_delete(duplicates):
    if not duplicates:
        print("\n  No duplicates loaded. Run a scan first (option 1).")
        return

    print("\n─────────────────────────────────────")
    print("  REMOVE DUPLICATES")
    print("─────────────────────────────────────")
    print(f"  {len(duplicates)} duplicate group(s) ready to process.")
    print(f"  Duplicates will be MOVED to: {BACKUP_DIR}")
    print("  (The first file in each group will be kept.)\n")

    confirm = input("  Type YES to proceed: ").strip().upper()
    if confirm != 'YES':
        print("  Cancelled.")
        return

    moved = 0
    failed = 0
    for hash_val, paths in duplicates.items():
        for dup in paths[1:]:
            if backup_and_delete(dup):
                moved += 1
            else:
                failed += 1

    print(f"\n  ✓ Done.  Moved: {moved}  |  Failed: {failed}")
    print(f"  Backups stored in: {BACKUP_DIR}")
    if failed:
        print(f"  Check log for errors: {LOG_FILE}")


def menu_view_backup():
    print("\n─────────────────────────────────────")
    print("  BACKUP FOLDER CONTENTS")
    print("─────────────────────────────────────")
    if not BACKUP_DIR.exists() or not any(BACKUP_DIR.iterdir()):
        print("  Backup folder is empty.")
        return

    files = list(BACKUP_DIR.iterdir())
    total = sum(f.stat().st_size for f in files if f.is_file())
    print(f"  Location: {BACKUP_DIR}")
    print(f"  Files: {len(files)}  |  Total size: {format_size(total)}\n")
    for f in sorted(files):
        print(f"    {f.name}  ({format_size(f.stat().st_size)})")


def main():
    print("\n╔══════════════════════════════════════╗")
    print("║     MUSIC DUPLICATE SCANNER  v1.1   ║")
    print("╚══════════════════════════════════════╝")

    duplicates = None

    while True:
        print("\n  1. Scan a directory for duplicates")
        print("  2. Remove duplicates (backup first)")
        print("  3. View backup folder")
        print("  4. Exit")
        print()
        choice = input("  Choose an option (1-4): ").strip()

        if choice == '1':
            duplicates = menu_scan()
        elif choice == '2':
            menu_delete(duplicates)
        elif choice == '3':
            menu_view_backup()
        elif choice == '4':
            print("\n  Goodbye!\n")
            break
        else:
            print("  Invalid option. Please enter 1, 2, 3, or 4.")


if __name__ == '__main__':
    main()
