import logging
import sys
import textwrap
from pathlib import Path
from typing import Final
from urllib.request import urlopen

_SOURCE_URL: Final = "https://data.iana.org/TLD/tlds-alpha-by-domain.txt"
_TARGET_PATH: Final = Path(__file__).resolve().parents[1] / "src" / "forenzo" / "core" / "directory" / "crawler" / "tlds.py"
_LINE_WIDTH: Final = 140
_TIMEOUT_S: Final = 30
_MODULE_TEMPLATE: Final = '''from typing import Final

IANA_TLDS_VERSION: Final = "{version}"
_IANA_TLD_TEXT: Final = """
{tlds}
"""
IANA_TLDS: Final = frozenset(_IANA_TLD_TEXT.split())
'''

_log = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    version, tlds = download_iana_tlds()
    write_tld_module(version, tlds)
    _log.info("wrote %d TLDs (version %s) to %s", len(tlds), version, _TARGET_PATH)
    return 0


def download_iana_tlds() -> tuple[str, list[str]]:
    with urlopen(_SOURCE_URL, timeout=_TIMEOUT_S) as response:
        lines: list[str] = response.read().decode("ascii").splitlines()
    version = lines[0].split()[2].rstrip(",")
    return version, sorted(line.strip().lower() for line in lines[1:] if line.strip())


def write_tld_module(version: str, tlds: list[str]) -> None:
    wrapped = textwrap.fill(" ".join(tlds), _LINE_WIDTH, break_long_words=False, break_on_hyphens=False)
    _TARGET_PATH.write_text(_MODULE_TEMPLATE.format(version=version, tlds=wrapped), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
