from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True, slots=True)
class SettingField:
    name: str
    label: str
    suffix: str
    scale: int


class ClearScope(Enum):
    PENDING = "clear pending"
    ALL = "clear all"
