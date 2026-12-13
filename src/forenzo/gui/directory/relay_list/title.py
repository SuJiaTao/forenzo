from PySide6.QtWidgets import QLabel

from forenzo.gui.directory.constants import VERDICT_TITLES
from forenzo.gui.directory.relay_list.constants import COUNT_TITLE_FORMAT, FIELD_SEPARATOR
from forenzo.gui.directory.relay_list.model import RelayListModel


class RelayListTitle(QLabel):
    def __init__(self, model: RelayListModel) -> None:
        super().__init__()
        self._model = model
        model.rowsInserted.connect(self.update_relay_count)
        model.rowsRemoved.connect(self.update_relay_count)
        model.modelReset.connect(self.update_relay_count)
        self.update_relay_count()

    def update_relay_count(self) -> None:
        counts = (COUNT_TITLE_FORMAT.format(title=title, count=self._model.count_relay_urls(verdict)) for verdict, title in VERDICT_TITLES.items())
        self.setText(FIELD_SEPARATOR.join(counts))
