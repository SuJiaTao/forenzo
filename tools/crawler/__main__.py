import sys

from tools.crawler.core.crawl import crawl, default_config
from tools.crawler.gui.app import run_app


def main() -> int:
    return run_app(crawl, default_config())


if __name__ == "__main__":
    sys.exit(main())
