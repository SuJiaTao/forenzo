from forenzo.gui.theme.model import Theme

_installed_themes: list[Theme] = []


def install_theme(theme: Theme) -> None:
    if _installed_themes:
        raise RuntimeError("theme already installed")
    _installed_themes.append(theme)


def current_theme() -> Theme:
    if not _installed_themes:
        raise RuntimeError("theme not installed")
    return _installed_themes[0]
