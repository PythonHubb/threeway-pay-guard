"""Command line entry point. Run `python main.py --help` to see all commands."""
import sys

from app.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
