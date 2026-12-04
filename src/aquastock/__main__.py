"""Allow ``python -m aquastock``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
