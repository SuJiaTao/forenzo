from functools import cache

from PySide6.QtGui import QIcon

from forenzo.assets.constants import BOOTSTRAP_ICON_DIRECTORY, ICON_EXTENSION


@cache
def load_bootstrap_icon(name: str) -> QIcon:
    path = (BOOTSTRAP_ICON_DIRECTORY / name).with_suffix(ICON_EXTENSION)
    if not path.is_file():
        raise FileNotFoundError(path)
    return QIcon(str(path))
