import sys

from forenzo.core.directory.crawler.crawl import build_default_config, crawl_relays
from forenzo.gui.directory.app import run_app


def main() -> int:
    return run_app(crawl_relays, build_default_config())


if __name__ == "__main__":
    sys.exit(main())
