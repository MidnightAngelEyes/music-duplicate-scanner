"""
File hashing module for identifying duplicate files
"""

import hashlib
import logging
from pathlib import Path
from typing import Tuple

from config import HASH_ALGORITHM, MIN_FILE_SIZE

logger = logging.getLogger(__name__)

# Buffer size for reading large files
BUFFER_SIZE = 1024 * 1024  # 1 MB


class FileHasher:
    """Handles file hashing for duplicate detection"""

    @staticmethod
    def calculate_file_hash(file_path: Path, algorithm: str = HASH_ALGORITHM) -> str:
        """
        Calculate hash of a file using specified algorithm
        
        Args:
            file_path: Path to the file
            algorithm: Hash algorithm (md5, sha256, sha512)
            
        Returns:
            Hexadecimal hash string
            
        Raises:
            IOError: If file cannot be read
            ValueError: If algorithm is not supported
        """
        if algorithm not in ['md5', 'sha256', 'sha512']:
            raise ValueError(f"Unsupported algorithm: {algorithm}")
        
        hasher = hashlib.new(algorithm)
        
        try:
            with open(file_path, 'rb') as f:
                while True:
                    chunk = f.read(BUFFER_SIZE)
                    if not chunk:
                        break
                    hasher.update(chunk)
            
            logger.debug(f"Calculated {algorithm} hash for {file_path}")
            return hasher.hexdigest()
        
        except IOError as e:
            logger.error(f"Failed to hash file {file_path}: {e}")
            raise

    @staticmethod
    def get_quick_hash(file_path: Path) -> str:
        """
        Get quick hash of file (first and last chunks)
        Faster than full file hash for initial comparison
        
        Args:
            file_path: Path to the file
            
        Returns:
            Hexadecimal hash string
        """
        hasher = hashlib.sha256()
        
        try:
            file_size = file_path.stat().st_size
            
            with open(file_path, 'rb') as f:
                # Hash first chunk
                chunk = f.read(BUFFER_SIZE)
                hasher.update(chunk)
                
                # Hash last chunk if file is large
                if file_size > BUFFER_SIZE * 2:
                    f.seek(-BUFFER_SIZE, 2)  # Seek to end - BUFFER_SIZE
                    chunk = f.read(BUFFER_SIZE)
                    hasher.update(chunk)
            
            return hasher.hexdigest()
        
        except IOError as e:
            logger.error(f"Failed to get quick hash for {file_path}: {e}")
            raise

    @staticmethod
    def get_file_signature(file_path: Path) -> Tuple[int, str]:
        """
        Get file signature (size + quick hash)
        Used for initial duplicate identification
        
        Args:
            file_path: Path to the file
            
        Returns:
            Tuple of (file_size, quick_hash)
        """
        try:
            file_size = file_path.stat().st_size
            quick_hash = FileHasher.get_quick_hash(file_path)
            return (file_size, quick_hash)
        except IOError as e:
            logger.error(f"Failed to get signature for {file_path}: {e}")
            raise
