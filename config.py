"""
Configuration for Music Duplicate Scanner
"""

import os
from pathlib import Path

# Audio file extensions to scan
AUDIO_EXTENSIONS = {
    '.mp3', '.flac', '.wav', '.m4a', '.aac',
    '.ogg', '.oga', '.wma', '.ape', '.alac',
    '.opus', '.wv', '.aiff', '.aifc', '.au'
}

# Hash algorithm
HASH_ALGORITHM = 'sha256'  # Options: md5, sha256, sha512

# Backup directory for deleted files
BACKUP_DIR = os.path.join(os.path.expanduser('~'), 'MusicDuplicateBackup')

# Create backup directory if it doesn't exist
os.makedirs(BACKUP_DIR, exist_ok=True)

# Logging configuration
LOG_LEVEL = 'INFO'
LOG_FILE = 'music_scanner.log'

# Naming scheme for organized files
# Available variables: {artist}, {album}, {title}, {year}, {track}
NAMING_SCHEME = '{artist}/{album}/{track:02d} - {title}'

# Cache file for storing scan results
CACHE_FILE = '.music_scanner_cache.json'

# Minimum file size to consider (bytes)
MIN_FILE_SIZE = 1024  # 1 KB

# Enable detailed logging
DEBUG_MODE = False
