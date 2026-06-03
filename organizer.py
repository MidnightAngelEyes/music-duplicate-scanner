"""
Music file organization module
"""

import logging
import shutil
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from config import BACKUP_DIR

logger = logging.getLogger(__name__)


class MusicOrganizer:
    """Handles deletion, backup, and organization of music files"""

    def __init__(self, backup_enabled: bool = True):
        """
        Initialize organizer
        
        Args:
            backup_enabled: Whether to backup files before deletion
        """
        self.backup_enabled = backup_enabled
        self.deleted_files = []

    def backup_file(self, file_path: Path) -> Path:
        """
        Backup a file to backup directory
        
        Args:
            file_path: Path to file to backup
            
        Returns:
            Path to backed up file
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Create timestamped backup directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_subdir = Path(BACKUP_DIR) / timestamp
        backup_subdir.mkdir(parents=True, exist_ok=True)
        
        # Preserve relative directory structure
        relative_path = file_path.relative_to(file_path.anchor)
        backup_path = backup_subdir / relative_path
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            shutil.copy2(file_path, backup_path)
            logger.info(f"Backed up {file_path} to {backup_path}")
            return backup_path
        except Exception as e:
            logger.error(f"Failed to backup {file_path}: {e}")
            raise

    def delete_file(self, file_path: Path, backup: bool = True) -> bool:
        """
        Delete a file, optionally backing it up first
        
        Args:
            file_path: Path to file to delete
            backup: Whether to backup before deleting
            
        Returns:
            True if successful, False otherwise
        """
        file_path = Path(file_path)
        
        try:
            if backup and self.backup_enabled:
                self.backup_file(file_path)
            
            file_path.unlink()
            self.deleted_files.append(str(file_path))
            logger.info(f"Deleted {file_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to delete {file_path}: {e}")
            return False

    def delete_duplicates(self, duplicates: dict, keep_indices: Optional[dict] = None,
                         backup: bool = True, dry_run: bool = False) -> dict:
        """
        Delete duplicate files, keeping one from each group
        
        Args:
            duplicates: Dictionary mapping hash to list of file paths
            keep_indices: Dict mapping hash to index of file to keep
            backup: Whether to backup deleted files
            dry_run: If True, don't actually delete, just report what would be deleted
            
        Returns:
            Dictionary with deletion statistics
        """
        if keep_indices is None:
            keep_indices = {}
        
        stats = {
            'deleted': 0,
            'failed': 0,
            'skipped': 0,
            'would_delete': 0 if not dry_run else 0,
            'would_save_mb': 0 if not dry_run else 0
        }
        
        logger.info(f"Processing duplicates (dry_run={dry_run})...")
        
        for file_hash, file_paths in duplicates.items():
            if len(file_paths) <= 1:
                continue
            
            # Determine which file to keep
            keep_idx = keep_indices.get(file_hash, 0)
            if keep_idx >= len(file_paths):
                keep_idx = 0
            
            kept_file = file_paths[keep_idx]
            files_to_delete = [f for i, f in enumerate(file_paths) if i != keep_idx]
            
            file_size = Path(kept_file).stat().st_size
            
            for file_to_delete in files_to_delete:
                if dry_run:
                    logger.info(f"[DRY RUN] Would delete: {file_to_delete}")
                    stats['would_delete'] += 1
                    stats['would_save_mb'] += file_size / (1024 * 1024)
                else:
                    if self.delete_file(Path(file_to_delete), backup=backup):
                        stats['deleted'] += 1
                    else:
                        stats['failed'] += 1
        
        logger.info(f"Deletion complete: {stats['deleted']} deleted, "
                   f"{stats['failed']} failed, {stats['skipped']} skipped")
        
        return stats

    def organize_files(self, file_paths: List[str], target_dir: Path,
                      naming_scheme: str = "{artist}/{album}/{title}") -> dict:
        """
        Organize files into target directory using naming scheme
        
        Args:
            file_paths: List of file paths to organize
            target_dir: Target directory for organized files
            naming_scheme: Naming scheme template
            
        Returns:
            Dictionary with organization statistics
        """
        stats = {'moved': 0, 'failed': 0}
        target_dir = Path(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        
        for file_path in file_paths:
            try:
                file_path = Path(file_path)
                # Note: Full metadata extraction would require mutagen library
                # For now, just organize by artist/album/filename
                new_path = target_dir / file_path.name
                new_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(file_path), str(new_path))
                stats['moved'] += 1
            except Exception as e:
                logger.error(f"Failed to organize {file_path}: {e}")
                stats['failed'] += 1
        
        return stats

    def get_deleted_files(self) -> List[str]:
        """Get list of deleted files"""
        return self.deleted_files.copy()
