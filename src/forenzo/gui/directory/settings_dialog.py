import math
from dataclasses import replace

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QLabel,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from forenzo.core.directory.refresh.constants import REFRESH_SETTING_LIMITS
from forenzo.core.directory.refresh.model import RefreshSettings
from forenzo.gui.directory.constants import (
    ADVANCED_SETTING_FIELDS,
    ADVANCED_SETTINGS_TITLE,
    MAIN_SETTING_FIELDS,
    MAIN_SETTINGS_TITLE,
    SETTING_DECIMALS,
    SETTING_FLOAT_STEP,
    SETTINGS_CARD_MIN_WIDTH,
    SETTINGS_DIALOG_ASPECT_RATIO,
    SETTINGS_DIALOG_TITLE,
)
from forenzo.gui.directory.model import SettingField
from forenzo.gui.theme.constants import CARD_OBJECT_NAME, CARD_PADDING, CARD_SPACING, LAYOUT_GAP
from forenzo.gui.ui.flow_layout import FlowLayout


class RefreshSettingsDialog(QDialog):
    def __init__(self, settings: RefreshSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(SETTINGS_DIALOG_TITLE)
        self._settings = settings
        self._spin_boxes: dict[str, tuple[QSpinBox | QDoubleSpinBox, int]] = {}
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        setting_cards = (
            self._build_settings_card(MAIN_SETTINGS_TITLE, MAIN_SETTING_FIELDS),
            self._build_settings_card(ADVANCED_SETTINGS_TITLE, ADVANCED_SETTING_FIELDS),
        )
        cards = QWidget()
        flow = FlowLayout(cards)
        flow.setContentsMargins(0, 0, 0, 0)
        flow.setSpacing(CARD_SPACING)
        for card in setting_cards:
            flow.addWidget(card)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(cards)
        layout = QVBoxLayout(self)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(scroll, 1)
        layout.addWidget(buttons)
        input_width = max(spin_box.sizeHint().width() for spin_box, _ in self._spin_boxes.values())
        for spin_box, _ in self._spin_boxes.values():
            spin_box.setFixedWidth(input_width)
        largest_card = QSize()
        for card in setting_cards:
            largest_card = largest_card.expandedTo(card.sizeHint())
        scroll.setMinimumSize(largest_card.width() + scroll.verticalScrollBar().sizeHint().width(), largest_card.height())
        margins = layout.contentsMargins()
        content = cards.sizeHint()
        width = content.width() + margins.left() + margins.right()
        height = content.height() + LAYOUT_GAP + buttons.sizeHint().height() + margins.top() + margins.bottom()
        self.resize(max(width, math.ceil(height * SETTINGS_DIALOG_ASPECT_RATIO)), height)

    def read_refresh_settings(self) -> RefreshSettings:
        values: dict[str, object] = {}
        for name, (spin_box, scale) in self._spin_boxes.items():
            values[name] = spin_box.value() * scale if isinstance(spin_box, QDoubleSpinBox) else round(spin_box.value() * scale)
        return replace(self._settings, **values)

    def _build_settings_card(self, title: str, setting_fields: tuple[SettingField, ...]) -> QFrame:
        card = QFrame()
        card.setObjectName(CARD_OBJECT_NAME)
        card.setMinimumWidth(SETTINGS_CARD_MIN_WIDTH)
        layout = QGridLayout(card)
        layout.setContentsMargins(CARD_PADDING, CARD_PADDING, CARD_PADDING, CARD_PADDING)
        layout.setVerticalSpacing(LAYOUT_GAP)
        layout.setHorizontalSpacing(CARD_SPACING)
        layout.setColumnStretch(1, 1)
        heading = QLabel(title)
        font = heading.font()
        font.setBold(True)
        heading.setFont(font)
        layout.addWidget(heading, 0, 0, 1, 2)
        for row, setting in enumerate(setting_fields, start=1):
            layout.addWidget(QLabel(setting.label), row, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            layout.addWidget(self._build_setting_spin_box(setting), row, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return card

    def _build_setting_spin_box(self, setting: SettingField) -> QSpinBox | QDoubleSpinBox:
        low, high = REFRESH_SETTING_LIMITS[setting.name]
        value = getattr(self._settings, setting.name)
        if isinstance(value, float):
            spin_box = QDoubleSpinBox()
            spin_box.setDecimals(SETTING_DECIMALS)
            spin_box.setSingleStep(SETTING_FLOAT_STEP)
            spin_box.setRange(low / setting.scale, high / setting.scale)
            spin_box.setValue(value / setting.scale)
        else:
            spin_box = QSpinBox()
            spin_box.setRange(round(low / setting.scale), round(high / setting.scale))
            spin_box.setValue(round(value / setting.scale))
        spin_box.setSuffix(setting.suffix)
        self._spin_boxes[setting.name] = (spin_box, setting.scale)
        return spin_box
