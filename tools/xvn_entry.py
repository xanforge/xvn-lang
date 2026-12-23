"""PyInstaller entry point for the native `xvn` binary (see xvn.spec)."""
import sys

from xvn_lang.cli import main

if __name__ == "__main__":
    sys.exit(main())
