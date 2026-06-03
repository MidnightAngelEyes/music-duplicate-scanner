# Music Duplicate Scanner

A Python utility to scan directories for duplicate music files, organize them, and safely delete duplicates while keeping your music library organized.

## Features

- **Scan directories** for music files (MP3, FLAC, WAV, M4A, OGG, and more)
- **Identify duplicates** using file hash comparison
- **Filter duplicates** by size, duration, or metadata similarity
- **Interactive interface** to review and manage duplicates
- **Safe deletion** with backup tracking
- **Organize music** files with customizable naming schemes
- **Report generation** with detailed duplicate analysis

## Supported Audio Formats

- MP3
- FLAC
- WAV
- M4A (AAC/Apple Music)
- OGG Vorbis
- WMA
- APE

## Installation

1. Clone or download this project
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Basic Scanning

```python
python main.py --scan /path/to/music/folder
```

### Find Duplicates

```python
python main.py --find-duplicates /path/to/music/folder
```

### Interactive Mode

```python
python main.py --interactive /path/to/music/folder
```

### Safe Cleanup (Preview)

```python
python main.py --preview-cleanup /path/to/music/folder
```

### Delete Duplicates

```python
python main.py --delete-duplicates /path/to/music/folder
```

## Project Structure

```
music-duplicate-scanner/
├── main.py              # Entry point
├── scanner.py           # Music file scanning logic
├── hasher.py            # File hashing for duplicate detection
├── organizer.py         # Music file organization
├── ui.py                # Interactive user interface
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

## Configuration

Edit `config.py` to customize:
- Audio file extensions to scan
- Hash algorithm (MD5, SHA256)
- Naming scheme for organized files
- Backup directory location
- Logging level

## Safety Features

- Preview mode to see what would be deleted before confirmation
- Backup directory to store deleted files
- Detailed logging of all operations
- Confirmation prompts before any deletion
- Dry-run mode for testing

## Performance Notes

- Large libraries (10,000+ files) may take several minutes to scan
- Hashing speed depends on file sizes and disk speed
- Results are cached for faster subsequent operations

## License

MIT License
