from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from forenzo.core.content.format import format_event_json
from forenzo.core.directory.model import RelayRecord
from forenzo.core.directory.summary import read_relay_summary
from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.gui.directory.constants import RELAY_CARD_ICON_SIZE, RELAY_CARD_OBJECT_NAME, RELAY_CARD_STYLE
from forenzo.gui.directory.relay_list.format import format_relay_label
from forenzo.gui.identicon.label import build_identicon_label
from forenzo.gui.shared.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_PADDING, LAYOUT_GAP
from forenzo.gui.shared.field_table import FieldTable
from forenzo.gui.shared.json_switch_view import JsonSwitchView
from forenzo.gui.shared.title_block import TitleBlock
from forenzo.gui.theme.current import current_theme


class RelayCard(QFrame):
    def __init__(self, record: RelayRecord) -> None:
        super().__init__()
        self.setObjectName(RELAY_CARD_OBJECT_NAME)
        self.setStyleSheet(
            RELAY_CARD_STYLE.format(
                name=RELAY_CARD_OBJECT_NAME,
                width=CARD_BORDER_WIDTH,
                border=current_theme().card_border,
                radius=CARD_BORDER_RADIUS,
            )
        )
        summary = read_relay_summary(record)
        title = TitleBlock(bold_name=True)
        title.show_title_text(summary.name or format_relay_label(record.url), record.url)
        fields = QWidget()
        fields_layout = QVBoxLayout(fields)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        fields_layout.setSpacing(LAYOUT_GAP)
        for rows in (summary.check_rows, summary.info_rows, summary.nip_rows, summary.origin_rows):
            table = FieldTable()
            fields_layout.addWidget(table)
            table.show_field_rows(rows)
        body = JsonSwitchView(fields)
        body.show_json_text(format_event_json(record.info.raw_json) if record.info is not None else "")
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(build_identicon_label(LATTICE_IDENTICON_STYLE, record.url.encode(), RELAY_CARD_ICON_SIZE))
        header.addWidget(title, 1)
        header.addWidget(body.json_toggle, 0, Qt.AlignmentFlag.AlignTop)
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, inset, inset, inset)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(body)
