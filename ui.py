"""
Interactive user interface for Music Duplicate Scanner
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class InteractiveUI:
    """Provides interactive menu interface for managing duplicates"""

    def __init__(self):
        """Initialize the UI"""
        self.selected_files = set()

    @staticmethod
    def print_header(title: str):
        """Print a formatted header"""
        print(f"\n{'=' * 60}")
        print(f"  {title}")
        print(f"{'=' * 60}\n")

    @staticmethod
    def print_menu(options: Dict[str, str]):
        """Print a menu of options"""
        for key, value in options.items():
            print(f"  {key}) {value}")
        print()

    @staticmethod
    def get_input(prompt: str, default: Optional[str] = None) -> str:
        """Get user input with optional default"""
        if default:
            prompt = f"{prompt} [{default}]: "
        else:
            prompt = f"{prompt}: "
        
        value = input(prompt).strip()
        return value if value else default

    @staticmethod
    def get_yes_no(prompt: str) -> bool:
        """Get yes/no confirmation from user"""
        while True:
            response = input(f"{prompt} (y/n): ").strip().lower()
            if response in ['y', 'yes']:
                return True
            elif response in ['n', 'no']:
                return False
            else:
                print("Please enter 'y' or 'n'")

    def display_duplicates(self, duplicates: Dict, file_info: Dict, limit: int = 10):
        """
        Display duplicate groups to user
        
        Args:
            duplicates: Dictionary mapping hash to list of file paths
            file_info: Dictionary with file information
            limit: Maximum groups to display
        """
        self.print_header("DUPLICATE FILES FOUND")
        
        if not duplicates:
            print("No duplicates found!\n")
            return
        
        total_groups = len(duplicates)
        total_wasted = 0
        
        for i, (file_hash, files) in enumerate(list(duplicates.items())[:limit], 1):
            file_size = file_info.get(files[0], {}).get('size', 0)
            wasted = file_size * (len(files) - 1)
            total_wasted += wasted
            
            print(f"Group {i}: {len(files)} files, {wasted / (1024*1024):.2f} MB wasted")
            for j, file_path in enumerate(files, 1):
                size_mb = file_info.get(file_path, {}).get('size', 0) / (1024*1024)
                marker = " [KEEP]" if j == 1 else ""
                print(f"  {j}. {Path(file_path).name} ({size_mb:.2f} MB){marker}")
            print()
        
        if total_groups > limit:
            print(f"... and {total_groups - limit} more groups\n")
        
        print(f"Total wasted space: {total_wasted / (1024*1024):.2f} MB")
        print(f"Total duplicate groups: {total_groups}\n")

    def choose_action(self) -> str:
        """Let user choose next action"""
        self.print_header("WHAT WOULD YOU LIKE TO DO?")
        
        options = {
            '1': 'Preview cleanup (see what would be deleted)',
            '2': 'Delete duplicates and backup',
            '3': 'Select specific files to delete',
            '4': 'Organize music library',
            '5': 'View detailed statistics',
            '6': 'Exit'
        }
        
        self.print_menu(options)
        
        while True:
            choice = self.get_input("Enter your choice").strip()
            if choice in options:
                return choice
            print("Invalid choice. Please try again.\n")

    @staticmethod
    def display_stats(stats: Dict):
        """Display statistics about duplicates"""
        InteractiveUI.print_header("DUPLICATE STATISTICS")
        
        print(f"Total files scanned: {stats.get('total_files_scanned', 0)}")
        print(f"Duplicate groups found: {stats.get('duplicate_groups', 0)}")
        print(f"Duplicate files: {stats.get('duplicate_files', 0)}")
        print(f"Wasted space: {stats.get('wasted_space_mb', 0)} MB\n")

    @staticmethod
    def confirm_deletion(stats: Dict) -> bool:
        """Ask user to confirm deletion"""
        print("\nDeletion Summary:")
        print(f"  Files to delete: {stats.get('deleted', stats.get('would_delete', 0))}")
        print(f"  Space to save: {stats.get('would_save_mb', 0):.2f} MB")
        print("\nBackup location: ~/MusicDuplicateBackup")
        
        return InteractiveUI.get_yes_no("\n⚠️  CONFIRM DELETION")

    @staticmethod
    def display_completion(deleted: int, saved_mb: float, backup_dir: str):
        """Display completion message"""
        InteractiveUI.print_header("CLEANUP COMPLETE!")
        
        print(f"✓ Deleted {deleted} duplicate files")
        print(f"✓ Freed up {saved_mb:.2f} MB of space")
        print(f"✓ Backups stored in: {backup_dir}\n")

    @staticmethod
    def prompt_for_directory() -> Path:
        """Prompt user for a directory to scan"""
        while True:
            dir_path = InteractiveUI.get_input("Enter the directory to scan")
            path = Path(dir_path).expanduser()
            
            if path.exists() and path.is_dir():
                return path
            else:
                print(f"Directory not found: {path}\n")

    @staticmethod
    def display_error(message: str):
        """Display an error message"""
        print(f"\n❌ ERROR: {message}\n")

    @staticmethod
    def display_warning(message: str):
        """Display a warning message"""
        print(f"\n⚠️  WARNING: {message}\n")
