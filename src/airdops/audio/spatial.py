"""Windows Sonic spatial sound on an audio endpoint (no admin rights needed).

Uses the public WinRT API ``Windows.Media.Audio.SpatialAudioDeviceConfiguration``,
the same setting as *Settings > Sound > (device) > Spatial audio*. The audio
worker thread is a COM STA, so each (rare) call runs on a short-lived helper
thread with its own event loop and is waited for here.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any, Coroutine, Optional

log = logging.getLogger(__name__)

# Device interface class for audio render endpoints (KSCATEGORY_AUDIO render).
_RENDER_INTERFACE = "{e6327cad-dcec-4949-ae8a-991e976a79d2}"
_TIMEOUT_S = 5.0


def device_interface_id(endpoint_id: str) -> str:
    """Core Audio endpoint id -> the device id WinRT media APIs expect."""
    return "\\\\?\\SWD#MMDEVAPI#" + endpoint_id + "#" + _RENDER_INTERFACE


def _run(coro: Coroutine) -> Any:
    box: dict[str, Any] = {}

    def runner() -> None:
        try:
            box["value"] = asyncio.run(coro)
        except BaseException as exc:  # noqa: BLE001
            box["error"] = exc

    t = threading.Thread(target=runner, name="airdops-spatial", daemon=True)
    t.start()
    t.join(_TIMEOUT_S)
    if t.is_alive():
        raise TimeoutError("spatial sound call timed out")
    if "error" in box:
        raise box["error"]
    return box.get("value")


class WinSpatial:
    def _run(self, coro: Coroutine) -> Any:
        return _run(coro)

    def get(self, endpoint_id: str) -> Optional[str]:
        async def probe() -> Optional[str]:
            from winrt.windows.media.audio import SpatialAudioDeviceConfiguration, SpatialAudioFormatSubtype

            cfg = SpatialAudioDeviceConfiguration.get_for_device_id(device_interface_id(endpoint_id))
            if not cfg.is_spatial_audio_supported:
                return None
            if not cfg.is_spatial_audio_format_supported(SpatialAudioFormatSubtype.windows_sonic):
                return None
            return str(cfg.default_spatial_audio_format or "").upper() or None

        try:
            return self._run(probe())
        except Exception as exc:  # noqa: BLE001
            log.info("spatial sound unavailable: %s", exc)
            return None

    def set(self, endpoint_id: str, fmt: str) -> bool:
        async def apply() -> bool:
            from winrt.windows.media.audio import SpatialAudioDeviceConfiguration

            cfg = SpatialAudioDeviceConfiguration.get_for_device_id(device_interface_id(endpoint_id))
            result = await cfg.set_default_spatial_audio_format_async(fmt)
            ok = int(result.status) == 0  # SpatialAudioFormatConfigurationStatus.SUCCEEDED
            if not ok:
                log.info("Windows refused the spatial sound change (status %s)", int(result.status))
            return ok

        try:
            return bool(self._run(apply()))
        except Exception as exc:  # noqa: BLE001
            log.info("spatial sound change failed: %s", exc)
            return False
