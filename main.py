"""
Music Duplicate Scanner - Main Entry Point
Scans for, identifies, and safely deletes duplicate music files
"""

import logging
import argparse
import sys
from pathlib import Path

from config import LOG_LEVEL, LOG_FILE, BACKUP_DIR
from scanner import MusicScanner
from organizer import MusicOrganizer
from ui import InteractiveUI

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def scan_command(args):
    """Execute scan command"""
    directory = Path(args.directory).expanduser()
    
    if not directory.exists():
        print(f"Error: Directory does not exist: {directory}")
        sys.exit(1)
    
    print(f"\nScanning {directory}...")
    scanner = MusicScanner(use_cache=not args.no_cache)
    
    try:
        files_by_ext = scanner.scan_directory(directory, recursive=args.recursive)
        
        print(f"\n{'='*60}")
        print(f"Scan Results:")
        print(f"{'='*60}\n")
        
        for ext, files in sorted(files_by_ext.items()):
            print(f"{ext}: {len(files)} files")
        
        print(f"\nTotal audio files found: {len(scanner.file_info)}")
        
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def find_command(args):
    """Execute find-duplicates command"""
    directory = Path(args.directory).expanduser()
    
    if not directory.exists():
        print(f"Error: Directory does not exist: {directory}")
        sys.exit(1)
    
    print(f"\nScanning {directory} for duplicates...")
    scanner = MusicScanner(use_cache=not args.no_cache)
    
    try:
        scanner.scan_directory(directory, recursive=args.recursive)
        duplicates = scanner.find_duplicates(verify_full_hash=args.verify_hash)
        stats = scanner.get_duplicate_stats()
        
        print(f"\n{'='*60}")
        print(f"Duplicate Analysis:")
        print(f"{'='*60}\n")
        print(f"Duplicate groups: {stats['duplicate_groups']}")
        print(f"Duplicate files: {stats['duplicate_files']}")
        print(f"Wasted space: {stats['wasted_space_mb']} MB")
        print(f"Total files scanned: {stats['total_files_scanned']}\n")
        
        if duplicates and args.verbose:
            ui = InteractiveUI()
            ui.display_duplicates(duplicates, scanner.file_info, limit=5)
        
    except Exception as e:
        logger.error(f"Find duplicates failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def preview_command(args):
    """Execute preview cleanup command"""
    directory = Path(args.directory).expanduser()
    
    if not directory.exists():
        print(f"Error: Directory does not exist: {directory}")
        sys.exit(1)
    
    print(f"\nScanning {directory} for duplicates...")
    scanner = MusicScanner(use_cache=not args.no_cache)
    organizer = MusicOrganizer(backup_enabled=True)
    
    try:
        scanner.scan_directory(directory, recursive=args.recursive)
        duplicates = scanner.find_duplicates(verify_full_hash=True)
        
        if not duplicates:
            print("No duplicates found!\n")
            return
        
        print("\nPreview of files that would be deleted:\n")
        
        total_files = 0
        total_space = 0
        
        for file_hash, files in duplicates.items():
            if len(files) > 1:
                kept_file = files[0]
                file_size = scanner.file_info[kept_file]['size']
                
                print(f"Keeping: {Path(kept_file).name}")
                for file_path in files[1:]:
                    total_files += 1
                    total_space += file_size
                    print(f"  ✗ Would delete: {Path(file_path).name}")
                print()
        
        print(f"\nSummary:")
        print(f"Files to delete: {total_files}")
        print(f"Space to save: {total_space / (1024*1024):.2f} MB")
        print(f"Backup location: {BACKUP_DIR}\n")
        
    except Exception as e:
        logger.error(f"Preview failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def delete_command(args):
    """Execute delete duplicates command"""
    directory = Path(args.directory).expanduser()
    
    if not directory.exists():
        print(f"Error: Directory does not exist: {directory}")
        sys.exit(1)
    
    print(f"\nScanning {directory} for duplicates...")
    scanner = MusicScanner(use_cache=not args.no_cache)
    organizer = MusicOrganizer(backup_enabled=not args.no_backup)
    
    try:
        scanner.scan_directory(directory, recursive=args.recursive)
        duplicates = scanner.find_duplicates(verify_full_hash=True)
        
        if not duplicates:
            print("No duplicates found!\n")
            return
        
        stats = scanner.get_duplicate_stats()
        ui = InteractiveUI()
        ui.display_stats(stats)
        
        if not ui.confirm_deletion(stats):
            print("Cleanup cancelled.\n")
            return
        
        # Perform deletion
        deletion_stats = organizer.delete_duplicates(
            duplicates,
            backup=not args.no_backup,
            dry_run=False
        )
        
        ui.display_completion(
            deletion_stats['deleted'],
            stats['wasted_space_mb'],
            BACKUP_DIR
        )
        
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def interactive_command(args):
    """Execute interactive mode"""
    ui = InteractiveUI()
    directory = Path(args.directory).expanduser() if args.directory else None
    
    ui.print_header("MUSIC DUPLICATE SCANNER")
    print("Welcome to Music Duplicate Scanner!")
    print("This tool will help you find and safely delete duplicate music files.\n")
    
    # Get directory if not provided
    if not directory:
        directory = ui.prompt_for_directory()
    elif not directory.exists():
        print(f"Error: Directory does not exist: {directory}")
        sys.exit(1)
    
    # Scan directory
    print(f"\nScanning {directory}...")
    scanner = MusicScanner(use_cache=True)
    
    try:
        scanner.scan_directory(directory, recursive=True)
        duplicates = scanner.find_duplicates(verify_full_hash=True)
        stats = scanner.get_duplicate_stats()
        
        if not duplicates:
            print("\n✓ No duplicates found! Your library is clean.\n")
            return
        
        # Display duplicates
        ui.display_duplicates(duplicates, scanner.file_info)
        
        # Main loop
        organizer = MusicOrganizer()
        while True:
            action = ui.choose_action()
            
            if action == '1':
                # Preview cleanup
                deletion_stats = organizer.delete_duplicates(
                    duplicates,
                    backup=True,
                    dry_run=True
                )
                print(f"Would delete: {deletion_stats['would_delete']} files")
                print(f"Would save: {deletion_stats['would_save_mb']:.2f} MB\n")
            
            elif action == '2':
                # Delete duplicates
                if ui.confirm_deletion(deletion_stats if 'deletion_stats' in locals() else stats):
                    deletion_stats = organizer.delete_duplicates(duplicates, backup=True)
                    ui.display_completion(deletion_stats['deleted'], stats['wasted_space_mb'], BACKUP_DIR)
                    break
            
            elif action == '5':
                # View statistics
                ui.display_stats(stats)
            
            elif action == '6':
                print("Goodbye!\n")
                break
            
            else:
                ui.display_warning("Feature not yet implemented")
    
    except Exception as e:
        logger.error(f"Error: {e}")
        ui.display_error(str(e))
        sys.exit(1)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Music Duplicate Scanner - Find and delete duplicate audio files'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Scan command
    scan_parser = subparsers.add_parser('scan', help='Scan directory for audio files')
    scan_parser.add_argument('directory', help='Directory to scan')
    scan_parser.add_argument('--no-recursive', dest='recursive', action='store_false',
                            help='Don\'t scan subdirectories')
    scan_parser.add_argument('--no-cache', action='store_true', help='Don\'t use cache')
    scan_parser.set_defaults(func=scan_command, recursive=True)
    
    # Find duplicates command
    find_parser = subparsers.add_parser('find-duplicates', help='Find duplicate files')
    find_parser.add_argument('directory', help='Directory to scan')
    find_parser.add_argument('--no-recursive', dest='recursive', action='store_false',
                            help='Don\'t scan subdirectories')
    find_parser.add_argument('--no-cache', action='store_true', help='Don\'t use cache')
    find_parser.add_argument('-v', '--verbose', action='store_true',
                            help='Show details about duplicates')
    find_parser.add_argument('--no-verify', dest='verify_hash', action='store_false',
                            help='Don\'t verify with full file hash')
    find_parser.set_defaults(func=find_command, recursive=True, verify_hash=True)
    
    # Preview cleanup command
    preview_parser = subparsers.add_parser('preview-cleanup', help='Preview cleanup without deleting')
    preview_parser.add_argument('directory', help='Directory to scan')
    preview_parser.add_argument('--no-recursive', dest='recursive', action='store_false',
                               help='Don\'t scan subdirectories')
    preview_parser.add_argument('--no-cache', action='store_true', help='Don\'t use cache')
    preview_parser.set_defaults(func=preview_command, recursive=True)
    
    # Delete command
    delete_parser = subparsers.add_parser('delete-duplicates', help='Delete duplicate files')
    delete_parser.add_argument('directory', help='Directory to scan')
    delete_parser.add_argument('--no-recursive', dest='recursive', action='store_false',
                              help='Don\'t scan subdirectories')
    delete_parser.add_argument('--no-cache', action='store_true', help='Don\'t use cache')
    delete_parser.add_argument('--no-backup', action='store_true', help='Don\'t backup deleted files')
    delete_parser.set_defaults(func=delete_command, recursive=True)
    
    # Interactive mode
    interactive_parser = subparsers.add_parser('interactive', help='Interactive mode')
    interactive_parser.add_argument('directory', nargs='?', default=None,
                                   help='Directory to scan (optional)')
    interactive_parser.set_defaults(func=interactive_command)
    
    # Parse arguments
    args = parser.parse_args()
    
    if not args.command:
        # Default to interactive mode
        args.command = 'interactive'
        args.func = interactive_command
        args.directory = None
    
    # Execute command
    try:
        args.func(args)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
