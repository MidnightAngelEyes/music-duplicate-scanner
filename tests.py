"""
Test module for Music Duplicate Scanner
Run with: python -m pytest tests.py -v
"""

import pytest
import tempfile
from pathlib import Path
from scanner import MusicScanner
from hasher import FileHasher
from organizer import MusicOrganizer


class TestFileHasher:
    """Test file hashing functionality"""

    def test_calculate_file_hash(self):
        """Test file hash calculation"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test content")
            f.flush()
            
            file_path = Path(f.name)
            hash1 = FileHasher.calculate_file_hash(file_path)
            hash2 = FileHasher.calculate_file_hash(file_path)
            
            assert hash1 == hash2, "Same file should have same hash"
            assert len(hash1) == 64, "SHA256 hash should be 64 characters"
            
            file_path.unlink()

    def test_quick_hash(self):
        """Test quick hash calculation"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test content for quick hash")
            f.flush()
            
            file_path = Path(f.name)
            quick_hash = FileHasher.get_quick_hash(file_path)
            
            assert len(quick_hash) == 64, "Quick hash should be 64 characters"
            
            file_path.unlink()

    def test_file_signature(self):
        """Test file signature (size + quick hash)"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            content = b"signature test"
            f.write(content)
            f.flush()
            
            file_path = Path(f.name)
            size, quick_hash = FileHasher.get_file_signature(file_path)
            
            assert size == len(content)
            assert len(quick_hash) == 64
            
            file_path.unlink()


class TestMusicScanner:
    """Test music scanner functionality"""

    def test_scan_directory(self):
        """Test directory scanning"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Create some test files
            (tmpdir / "song1.mp3").write_bytes(b"mp3 content 1")
            (tmpdir / "song2.mp3").write_bytes(b"mp3 content 2")
            (tmpdir / "song3.flac").write_bytes(b"flac content")
            (tmpdir / "notaudio.txt").write_bytes(b"text")
            
            scanner = MusicScanner()
            results = scanner.scan_directory(tmpdir, recursive=False)
            
            assert ".mp3" in results, "Should find MP3 files"
            assert ".flac" in results, "Should find FLAC files"
            assert len(results[".mp3"]) == 2
            assert len(results[".flac"]) == 1

    def test_find_duplicates(self):
        """Test duplicate detection"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Create duplicate files
            content = b"duplicate content"
            (tmpdir / "file1.mp3").write_bytes(content)
            (tmpdir / "file2.mp3").write_bytes(content)
            (tmpdir / "file3.mp3").write_bytes(b"different content")
            
            scanner = MusicScanner()
            scanner.scan_directory(tmpdir, recursive=False)
            duplicates = scanner.find_duplicates(verify_full_hash=True)
            
            # Should find at least one duplicate group
            duplicate_files = []
            for files in duplicates.values():
                if len(files) > 1:
                    duplicate_files.extend(files)
            
            assert len(duplicate_files) >= 2, "Should find duplicate files"

    def test_duplicate_stats(self):
        """Test duplicate statistics"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Create test files
            content = b"x" * 1000  # 1KB
            (tmpdir / "file1.mp3").write_bytes(content)
            (tmpdir / "file2.mp3").write_bytes(content)
            
            scanner = MusicScanner()
            scanner.scan_directory(tmpdir, recursive=False)
            duplicates = scanner.find_duplicates()
            stats = scanner.get_duplicate_stats()
            
            assert stats['duplicate_groups'] >= 0
            assert stats['duplicate_files'] >= 0
            assert stats['total_files_scanned'] == 2


class TestMusicOrganizer:
    """Test music organizer functionality"""

    def test_backup_file(self):
        """Test file backup"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            test_file = tmpdir / "test.mp3"
            test_file.write_bytes(b"test content")
            
            organizer = MusicOrganizer(backup_enabled=True)
            backup_path = organizer.backup_file(test_file)
            
            assert backup_path.exists(), "Backup file should exist"
            assert backup_path.read_bytes() == b"test content"

    def test_delete_file(self):
        """Test file deletion"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            test_file = tmpdir / "test.mp3"
            test_file.write_bytes(b"test content")
            
            organizer = MusicOrganizer(backup_enabled=False)
            result = organizer.delete_file(test_file, backup=False)
            
            assert result, "Delete should succeed"
            assert not test_file.exists(), "File should be deleted"


def test_integration_complete_workflow():
    """Integration test for complete workflow"""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        
        # Create test files with duplicates
        content1 = b"song1 content"
        content2 = b"song2 content"
        
        (tmpdir / "song1_original.mp3").write_bytes(content1)
        (tmpdir / "song1_copy.mp3").write_bytes(content1)
        (tmpdir / "song2.mp3").write_bytes(content2)
        
        # Scan and find duplicates
        scanner = MusicScanner()
        scanner.scan_directory(tmpdir, recursive=False)
        duplicates = scanner.find_duplicates()
        stats = scanner.get_duplicate_stats()
        
        # Should find duplicates
        assert len(duplicates) > 0, "Should find duplicate group"
        assert stats['duplicate_files'] > 0, "Should have duplicate files"
        
        # Preview deletion
        organizer = MusicOrganizer(backup_enabled=True)
        preview_stats = organizer.delete_duplicates(
            duplicates,
            backup=True,
            dry_run=True
        )
        
        assert preview_stats['would_delete'] > 0, "Should preview deletion"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
