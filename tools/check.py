import argparse
import logging
import subprocess
import sys
from typing import Final

type Step = tuple[str, ...]

_CHECK_STEPS: Final[tuple[Step, ...]] = (
    ("ruff", "check"),
    ("ruff", "format", "--check"),
    ("basedpyright",),
)
_FIX_STEPS: Final[tuple[Step, ...]] = (
    ("ruff", "check", "--fix"),
    ("ruff", "format"),
    ("basedpyright",),
)

_log = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ruff and basedpyright.")
    parser.add_argument(
        "--and-fix", action="store_true", help="apply ruff fixes and formatting"
    )
    fix: bool = parser.parse_args().and_fix
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    failed = [step for step in (_FIX_STEPS if fix else _CHECK_STEPS) if not _run(step)]
    for step in failed:
        _log.error("failed: %s", " ".join(step))
    return 1 if failed else 0


def _run(step: Step) -> bool:
    _log.info("> %s", " ".join(step))
    result = subprocess.run([sys.executable, "-m", *step], check=False)  # noqa: S603
    return result.returncode == 0


if __name__ == "__main__":
    sys.exit(main())
