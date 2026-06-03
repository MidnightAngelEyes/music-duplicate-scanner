import os
import hashlib
import shutil
import json
import logging
from pathlib import Path
from datetime import datetime
from collections import defaultdict

AUDIO_EXTENSIONS = {'.mp3', '.flac', '.wav', '.m4a', '.ogg', '.wma',
                    '.aac', '.opus', '.aiff', '.ape', '.m4b', '.wv', '.mpc'}

BACKUP_DIR = Path.home() / "MusicDuplicateBackup"
CACHE_FILE = Path.home() / ".music_scanner_cache.json"
LOG_FILE = Path.home() / "music_scanner.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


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


def scan_directory(directory):
    """Scan a directory recursively and return all audio files."""
    audio_files = []
    directory = Path(directory)
    if not directory.exists():
        print(f"  [!] Directory not found: {directory}")
        return audio_files
    for path in directory.rglob('*'):
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            audio_files.append(path)
    return audio_files


def find_duplicates(files):
    """Group files by full SHA-256 hash to find exact duplicates."""
    print(f"\n  Hashing {len(files)} files...", end='', flush=True)
    hash_groups = defaultdict(list)

    # Quick-hash first to reduce full-hash work
    quick_groups = defaultdict(list)
    for f in files:
        qh = get_file_hash(f, quick=True)
        if qh:
            quick_groups[qh].append(f)

    # Full hash only for files sharing a quick hash
    for qh, group in quick_groups.items():
        if len(group) < 2:
            continue
        for f in group:
            fh = get_file_hash(f, quick=False)
            if fh:
                hash_groups[fh].append(f)

    print(" done.")
    duplicates = {h: paths for h, paths in hash_groups.items() if len(paths) > 1}
    return duplicates


def backup_and_delete(file_path):
    """Move a file to the backup directory before deleting."""
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        dest = BACKUP_DIR / file_path.name
        # Avoid name collisions in backup
        counter = 1
        while dest.exists():
            dest = BACKUP_DIR / f"{file_path.stem}_{counter}{file_path.suffix}"
            counter += 1
        shutil.move(str(file_path), str(dest))
        logging.info(f"Moved duplicate to backup: {file_path} -> {dest}")
        return True
    except Exception as e:
        logging.error(f"Failed to backup {file_path}: {e}")
        return False


def format_size(bytes_val):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_val < 1024:
            return f"{bytes_val:.1f} {unit}"
        bytes_val /= 1024
    return f"{bytes_val:.1f} TB"


# ── Menu functions ──────────────────────────────────────────────────────────

def menu_scan():
    print("\n─────────────────────────────────────")
    print("  SCAN FOR DUPLICATES")
    print("─────────────────────────────────────")
    directory = input("  Enter directory to scan (e.g. C:/Users/you/Music): ").strip()
    if not directory:
        print("  No directory entered.")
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
        wasted = sum(sizes[1:])  # All but the first are "wasted"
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
        for dup in paths[1:]:  # Keep paths[0], remove the rest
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
    print("║     MUSIC DUPLICATE SCANNER  v1.0   ║")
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
