"""Run the local Steganography versus encryption example."""
import sys
from src.engine import run


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
