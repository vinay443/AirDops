"""What the UI shows - a plain snapshot built by the core, no Qt here."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class ViewState:
    connected: bool = False
    name: str = "AirPods"
    mode: str = "media"  # "media" | "game" | "call"
    battery_known: bool = False
    single_unit: bool = False
    left: Optional[int] = None
    right: Optional[int] = None
    case: Optional[int] = None
    # "" = live reading; otherwise when the case level was last seen ("12 min ago").
    case_seen: str = ""
    left_charging: bool = False
    right_charging: bool = False
    case_charging: bool = False
    left_in_ear: bool = False
    right_in_ear: bool = False
    mic_name: str = ""
    mics: tuple[str, ...] = field(default_factory=tuple)
    preferred_mic: str = ""
    cable_installed: bool = False
    ns_active: bool = False
    hfp_blocked: bool = False
    note: str = ""
    # settings
    noise_suppression: bool = True
    voice_gate: bool = False
    mic_gain_db: float = 0.0
    auto_pause_trigger: str = "one"
    hotkey: str = "Ctrl+Alt+M"
    prevent_ducking: bool = True
    spatial_sound: bool = False
    spatial: str = ""  # live state: "", "on", "unsupported", "denied"
    auto_pause: bool = True
    battery_notifications: bool = True
    start_with_windows: bool = False
    version: str = ""

    @property
    def lowest(self) -> Optional[int]:
        vals = [v for v in (self.left, self.right) if v is not None]
        return min(vals) if vals else None

    @property
    def mode_label(self) -> str:
        return MODE_LABELS.get(self.mode, "Media Mode")

    def status_line(self) -> str:
        if not self.connected:
            return "Not Connected"
        if self.left_in_ear or self.right_in_ear:
            return f"Connected · In Use · {self.mode_label}"
        return f"Connected · {self.mode_label}"

    def mode_caption(self) -> str:
        if self.mode == "media":
            if not self.connected:
                return "When your AirPods connect: best sound quality, AirPods mic off, nothing extra running."
            if self.hfp_blocked:
                return "Best sound for music and movies. The AirPods mic is off, so nothing can switch them to call quality."
            return "Best sound for music and movies, with nothing extra running."
        if self.mode == "game":
            if not self.connected:
                return "When your AirPods connect, sound stays full quality and your laptop mic is used."
            extra = " Spatial sound is on." if self.spatial == "on" else ""
            if self.hfp_blocked:
                return "Full-quality stereo with your laptop mic. Apps can't switch your AirPods into call mode." + extra
            return "Full-quality stereo sound with your laptop mic." + extra
        return "Uses the AirPods microphone. Windows lowers sound quality while the mic is in use."

    def spatial_subtitle(self) -> str:
        if self.spatial == "unsupported":
            return "Not available for these AirPods"
        if self.spatial == "denied":
            return "Windows didn't allow it"
        if self.mode == "game" and self.connected and self.spatial == "on":
            return "On · Windows Sonic"
        return "Windows Sonic · wider soundstage"


MODE_LABELS = {"media": "Media Mode", "game": "Game Mode", "call": "Call Mode"}

# One-line banner text when the hotkey switches modes.
MODE_BANNERS = {
    "media": "Best sound quality · nothing extra running",
    "game": "Full-quality sound · laptop mic",
    "call": "Using the AirPods microphone",
}
