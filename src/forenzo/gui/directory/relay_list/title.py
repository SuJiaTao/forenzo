from PySide6.QtCore import QAbstractItemModel
from PySide6.QtWidgets import QLabel

from forenzo.gui.directory.relay_list.constants import COUNT_TITLE_FORMAT


class RelayListTitle(QLabel):
    def __init__(self, title: str, model: QAbstractItemModel) -> None:
        super().__init__()
        self._title = title
        self._model = model
        model.rowsInserted.connect(self.update_relay_count)
        model.rowsRemoved.connect(self.update_relay_count)
        model.modelReset.connect(self.update_relay_count)
        self.update_relay_count()

    def update_relay_count(self) -> None:
        self.setText(COUNT_TITLE_FORMAT.format(title=self._title, count=self._model.rowCount()))
