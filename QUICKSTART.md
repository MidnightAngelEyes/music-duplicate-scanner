# Music Duplicate Scanner — Quick Start

## Setup (one time only)

Open Git Bash and run:

```bash
cd /c/Users/jcmor/music-duplicate-scanner
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

## Run the program

Every time you want to use it:

```bash
cd /c/Users/jcmor/music-duplicate-scanner
source venv/Scripts/activate
python scanner.py
```

## How it works

1. **Option 1 – Scan**: Enter your Music folder path (e.g. `C:/Users/jcmor/Music`)
   - Finds all audio files (MP3, FLAC, WAV, M4A, OGG, WMA, AAC, and more)
   - Groups exact duplicates and shows what would be removed

2. **Option 2 – Remove duplicates**: Moves duplicates to `~/MusicDuplicateBackup`
   - The FIRST copy of each duplicate is always kept
   - Nothing is permanently deleted — everything goes to backup first

3. **Option 3 – View backup**: Shows what's in the backup folder

## Restore a file

If you want a file back, it's in:
```
C:\Users\jcmor\MusicDuplicateBackup\
```
Just move it back manually.

## Log file

All operations are logged to:
```
C:\Users\jcmor\music_scanner.log
```
