import argparse
import sys
from pathlib import Path

from forenzo.gui.app.launch import run_app


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the forenzo GUI.")
    parser.add_argument("--and-profile", type=Path, metavar="PATH", help="profile the GUI thread and dump cProfile stats to PATH on exit")
    profile_path: Path | None = parser.parse_args().and_profile
    return run_app(profile_path)


if __name__ == "__main__":
    sys.exit(main())
