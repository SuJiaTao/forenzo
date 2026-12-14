from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.gui.widgets.constants import CONTENT_ICON_NAME, JSON_ICON_NAME, JSON_TOGGLE_SIZE
from forenzo.gui.widgets.icon_switch import IconSwitch
from forenzo.gui.widgets.wrapping_text_view import WrappingTextView


class JsonSwitchView(QWidget):
    def __init__(self, content: QWidget) -> None:
        super().__init__()
        self._content = content
        self._json_toggle = IconSwitch(load_bootstrap_icon(CONTENT_ICON_NAME), load_bootstrap_icon(JSON_ICON_NAME), JSON_TOGGLE_SIZE)
        self._json_toggle.toggled.connect(self._show_selected_page)
        self._json_text = ""
        self._json_view: WrappingTextView | None = None
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addWidget(content)
        self._show_selected_page()

    @property
    def json_toggle(self) -> IconSwitch:
        return self._json_toggle

    def show_json_text(self, text: str) -> None:
        self._json_text = text
        if self._json_view is not None:
            self._json_view.setPlainText(text)

    def _show_selected_page(self) -> None:
        json_shown = self._json_toggle.isChecked()
        if json_shown and self._json_view is None:
            self._json_view = WrappingTextView()
            self._json_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            self._json_view.setPlainText(self._json_text)
            self._layout.addWidget(self._json_view)
        if self._json_view is not None:
            self._json_view.setVisible(json_shown)
        self._content.setVisible(not json_shown)
