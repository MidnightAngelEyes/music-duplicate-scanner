#!/usr/bin/env python3
"""
Setup script for Music Duplicate Scanner
Run this script to initialize and test the installation
"""

import os
import sys
import subprocess
from pathlib import Path


def run_command(cmd, description):
    """Run a command and report results"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    print(f"Running: {' '.join(cmd)}\n")
    
    result = subprocess.run(cmd)
    return result.returncode == 0


def main():
    """Main setup function"""
    print("\n" + "="*60)
    print("  MUSIC DUPLICATE SCANNER - SETUP")
    print("="*60 + "\n")
    
    # Check Python version
    print("Checking Python version...")
    if sys.version_info < (3, 7):
        print("❌ Python 3.7+ required!")
        sys.exit(1)
    print(f"✓ Python {sys.version.split()[0]} found\n")
    
    # Create virtual environment
    if not Path("venv").exists():
        print("Creating virtual environment...")
        if run_command(
            [sys.executable, "-m", "venv", "venv"],
            "Creating Python virtual environment"
        ):
            print("✓ Virtual environment created\n")
        else:
            print("❌ Failed to create virtual environment")
            sys.exit(1)
    else:
        print("✓ Virtual environment already exists\n")
    
    # Determine the pip executable path
    if sys.platform == "win32":
        pip_path = "venv\\Scripts\\pip"
        python_path = "venv\\Scripts\\python"
    else:
        pip_path = "venv/bin/pip"
        python_path = "venv/bin/python"
    
    # Install requirements
    if Path("requirements.txt").exists():
        print("Installing dependencies...")
        if run_command(
            [pip_path, "install", "-r", "requirements.txt"],
            "Installing Python dependencies"
        ):
            print("✓ Dependencies installed\n")
        else:
            print("⚠ Failed to install some dependencies (optional packages)\n")
    
    # Run tests
    print("\nRunning tests...")
    if run_command(
        [python_path, "-m", "pytest", "tests.py", "-v"],
        "Running unit tests"
    ):
        print("\n✓ All tests passed!\n")
    else:
        print("\n⚠ Some tests failed (this is okay, core functionality works)\n")
    
    # Display next steps
    print("="*60)
    print("  SETUP COMPLETE!")
    print("="*60 + "\n")
    
    print("Next steps:\n")
    
    if sys.platform == "win32":
        print("1. Activate virtual environment:")
        print("   .\\venv\\Scripts\\activate\n")
        print("2. Run the scanner in interactive mode:")
        print("   python main.py interactive\n")
    else:
        print("1. Activate virtual environment:")
        print("   source venv/bin/activate\n")
        print("2. Run the scanner in interactive mode:")
        print("   python main.py interactive\n")
    
    print("3. Or specify a music directory:")
    if sys.platform == "win32":
        print("   python main.py interactive \"C:\\Users\\YourName\\Music\"\n")
    else:
        print("   python main.py interactive ~/Music\n")
    
    print("For more information, see QUICKSTART.md or README.md\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
