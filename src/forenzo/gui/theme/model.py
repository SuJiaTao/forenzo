from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Theme:
    window: str
    control: str
    control_hover: str
    control_pressed: str
    outline: str
    outline_hover: str
    progress: str
    card_border: str
    identicon_background: str
    media_disc: str
    text_dark: str
    text_light: str
    log_error: str
    log_warning: str
    relay_pending: str
    relay_processing: str
    relay_sweep: str
    relay_unusable: str
