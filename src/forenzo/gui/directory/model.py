from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SettingField:
    name: str
    label: str
    suffix: str
    scale: int
