"""Demo: six showcase questions over the fictional shop database.

Run: python demo.py  (or: sqlassist demo)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from sqlassist.cli import cmd_demo  # noqa: E402


class _Args:
    pass


def main() -> None:
    raise SystemExit(cmd_demo(_Args()))


if __name__ == "__main__":
    main()
