# AirDops

**Full-quality AirPods sound on Windows while you game and voice-chat.**

On Windows, the moment any app opens the AirPods microphone, Windows switches
the AirPods from the high-quality stereo Bluetooth mode (A2DP) to the old
"hands-free" phone-call mode (HFP). Game audio drops to mono, muffled,
phone-call quality. Macs avoid most of this with Apple's own AAC-ELD codec,
which Windows doesn't have and AirPods won't offer to a PC.

No app can change the codec. AirDops does the next best thing automatically,
and only while your AirPods are connected:

| | What AirDops does |
|---|---|
| 🎵 **Three modes** | **Media** (best sound for music and movies, nothing extra running), **Game** (full quality + laptop mic + extras) and **Call** (AirPods mic). |
| 🎧 **Full-quality game audio** | Keeps the AirPods in stereo mode by blocking their hands-free mic, so no game, Discord or Teams can drag them into call mode. |
| 🎙️ **A clean mic instead** | Switches your default mic to the laptop mic, with optional **AI noise suppression** (RNNoise) that removes keyboard clicks, fan and room noise before Discord hears you. |
| 🔊 **No volume ducking** | Stops Windows turning your game down by 80% whenever voice chat opens, and restores your setting afterwards. |
| 🔋 **Battery levels** | Left, right and case battery plus charging state in the tray, read from the same Bluetooth LE broadcast iPhones use. The case level is remembered after you take the buds out ("12 min ago"). Low-battery alerts. |
| 🌐 **Spatial sound** | Optional Windows Sonic for the AirPods in Game mode, for a wider soundstage; undone when you leave Game mode or quit. |
| 👂 **Ear detection** | Take a bud out and media pauses; put it back and it resumes, like on a Mac. |
| 📞 **Call mode** | One click to use the AirPods mic when you actually want it (e.g. walking away from the desk). |
| ↩️ **Undo everything** | Disconnect or quit and your normal Windows audio setup comes back. Crash-safe: changes are tracked on disk and undone next start. |

<p align="center">
  <img src="docs/screenshots/panel-connected-light.png" width="330" alt="AirDops panel, light mode">
  <img src="docs/screenshots/panel-connected-dark.png" width="330" alt="AirDops panel, dark mode">
</p>
<p align="center">
  <img src="docs/screenshots/toast-light.png" width="330" alt="Connected banner">
  <img src="docs/screenshots/welcome-light.png" width="330" alt="Welcome sheet">
</p>

## Install

1. From [Releases](../../releases), download **`AirDops-Setup.exe`** (recommended:
   installs for your user only with no admin prompt, adds a Start menu entry,
   and the uninstaller puts your Windows audio back) or
   **`AirDops-portable.zip`** (unzip anywhere and run `AirDops.exe` inside;
   nothing installed).
   Check either against `SHA256SUMS.txt` if you like: `Get-FileHash AirDops-Setup.exe`.
2. Run it. Windows SmartScreen may warn because the files aren't code-signed
   (signing certificates cost money). Choose *More info → Run anyway*. The
   source and the build that produced them are both public in this repo.
3. **For noise suppression (recommended):** install the free
   [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) and reboot. AirDops
   sends your cleaned-up mic into it and makes "CABLE Output" your default
   microphone. Without it, AirDops still works and uses the laptop mic directly.
4. A welcome sheet walks you through it the first time, including
   **Open at Login**.

In Discord, set *Input device* to **Default**, or to "CABLE Output" if you use
noise suppression. Then turn off Discord's own Krisp noise suppression, or keep
it if you like stacking.

## The app

AirDops opens as a normal window with its own taskbar button: drag it wherever
you like and it remembers the spot. It's designed like iOS Settings, follows
Windows light and dark mode (title bar included), and uses the Inter typeface.
Closing the window sends AirDops to the tray, because it has to keep running to
keep your sound full quality; click the AirPods icon in the tray to bring it
back, or use *Quit* to stop it and put Windows audio back.

* **Header**: your AirPods, their connection state, and whether they're in your ears.
* **Battery rings** for left, right and case, with charging indicators (green), and orange/red when low. The AirPods only report the case level while a bud is inside it, so after you take them out the case ring stays, dimmed, with when it was last seen.
* **Media / Game / Call** segmented control (see *The three modes* below).
* **Microphone**: pick the input. While noise suppression runs you also get a live **Input Level** meter and a **Mic Boost** slider, plus *Noise Suppression* and *Voice Gate* switches.
* **Game Mode**: *Keep Game Volume* (no ducking) and *Spatial Sound* (Windows Sonic).
* **AirPods & App**: *Automatic Ear Detection* (pause when either or both AirPods come out), *Low Battery Alerts*, *Open at Login*.
* **More**: Bluetooth settings, diagnostics, logs, the settings file, *Restore Windows Audio Settings*.

Press **Ctrl+Alt+M** anywhere, even in a game, to go to the next mode:
Media → Game → Call → Media (change or turn it off with `hotkey` in the settings file).

### The three modes

On Windows the AirPods' Bluetooth sound is the same AAC stereo stream whenever
their mic is off, so Media and Game sound the same out of the box. The
difference is what AirDops runs around it:

| | Media (default) | Game | Call |
|---|---|---|---|
| AirPods sound | Full-quality stereo | Full-quality stereo | Call quality while the mic is in use |
| AirPods mic | Off (blocked) | Off (blocked) | On, and the default mic |
| Default mic | Whatever it was before AirDops | Laptop mic (or VB-Cable with noise suppression) | AirPods |
| Noise suppression | Not running | Optional (RNNoise + VB-Cable) | Not running |
| Volume ducking | Windows' own setting | Off (*Keep Game Volume*) | Windows' own setting |
| Spatial sound | Your own setting | Optional Windows Sonic | Your own setting |

**"More range" in Game mode.** What a Windows app can and can't do:
* *Wider soundstage*: yes, the *Spatial Sound* switch turns on Windows Sonic
  for the AirPods (no admin rights needed) and puts your setting back when you
  leave Game mode or quit.
* *Louder than Windows' maximum, or an equaliser*: not without a virtual audio
  driver processing all sound, which AirDops doesn't install. The AirPods
  already get the full AAC stream at 100% volume.
* *Bluetooth distance*: an app can't change the radio's power. On laptops
  where Wi-Fi and Bluetooth share one card and antenna (most of them), using
  5 GHz Wi-Fi instead of 2.4 GHz and keeping a clear line of sight noticeably
  reduces dropouts.

When your AirPods connect, a banner slides in above the tray, like the
iPhone pop-up. Low-battery alerts use the same banner. Right-click the tray icon for a quick menu. The tray glyph is
monochrome and adapts to a light or dark taskbar, with an orange or red dot
when the battery is low. Launching AirDops again just brings the window to the front.

## Settings file

`%APPDATA%\AirDops\settings.json` (open it from *More → Edit Settings File*; changes apply after restarting AirDops):

| Key | Default | Meaning |
|---|---|---|
| `device_keywords` | `["AirPods"]` | Text that identifies your earbuds in Windows device names. Works with Beats too, e.g. `["AirPods", "Beats"]`. |
| `mode` | `"media"` | `"media"`, `"game"` or `"call"`. New installs start in Media; existing `"game"`/`"call"` settings are kept. |
| `preferred_mic` | `""` | Part of the name of the mic to use in Game mode (e.g. `"Yeti"`). Empty = laptop mic. |
| `mic_gain_db` | `0` | Extra mic boost after noise suppression (-12 to +24). |
| `auto_pause_trigger` | `"one"` | `"one"`: pause when either bud comes out. `"both"`: only when both do. |
| `low_battery_percent` | `20` | Notification threshold. |
| `spatial_sound` | `false` | Turn on Windows Sonic for the AirPods while in Game mode. |
| `hotkey` | `"Ctrl+Alt+M"` | Global shortcut that cycles Media → Game → Call, e.g. `"Ctrl+Shift+F9"`; `""` turns it off. Needs Ctrl, Alt or Win. |
| `ble_min_rssi` | `-70` | Ignore weaker AirPods broadcasts (filters out other people's AirPods). Use `-80` if battery never shows. |

## What AirPods Pro features can and can't work on Windows

✅ Through AirDops: battery for each bud and the case, charging status, ear
detection auto-pause/resume, full-quality stereo while chatting.

✅ Built into the AirPods, works on Windows anyway: press-and-hold the stem to
switch Noise Cancellation ↔ Transparency, stem press for play/pause/skip, and
swipe for volume on Pro 2.

❌ Not possible from a Windows app: Apple's two-way AAC-ELD codec, changing
ANC mode from the PC, Apple's Spatial Audio / head tracking (Windows Sonic is
Microsoft's own virtual surround, not Apple's), automatic switching
between Apple devices, Conversation Awareness and firmware updates. These rely
on Apple's private protocol, which Windows' Bluetooth stack doesn't expose to
apps. (Tested on Windows 11: see [docs/aap-research.md](docs/aap-research.md).)

## Size and speed

v0.4 cut the download by more than half: RNNoise is now built from Xiph's
source with its compact 8-bit model (3.6 MB instead of 14 MB, same output:
see `tests/test_rnnoise_quality.py`), NumPy is replaced by a tiny C helper,
and unused parts of Qt, OpenSSL and the C runtime are left out.

| Download | v0.3.0-beta.1 | v0.4.0-beta.1 |
|---|---|---|
| `AirDops-Setup.exe` | 52.5 MB | 21.6 MB |
| Portable | 70.4 MB (`AirDops.exe`) | 26.6 MB (`AirDops-portable.zip`) |

Measured by `AirDops.exe --bench report.txt` on GitHub's Windows build
machine (no AirPods attached), installed folder build:

| | Before the v0.4 runtime changes | v0.4.0-beta.1 |
|---|---|---|
| Launch to tray icon, first / second launch | 1.79 s / 0.59 s | 1.09 s / 0.58 s |
| CPU while idle in the tray | ≈0.1% of one core | 0.05–0.1% of one core (wakes every 2 s instead of every 0.35 s) |
| CPU with the panel open | 0.9–1.6% (measured including the fade-in) | ≈0.1% once open; the 50 ms level meter only runs while noise suppression is live |
| Memory while idle (working set / private) | 80 MB / 41 MB | 80 MB / 40 MB |
| Noise suppression, per 10 ms of audio | — | 0.25 ms (about 2.5% of one core) |

Most of the remaining size and memory is Qt and Python themselves. CI fails
if `AirDops-Setup.exe` grows past 21 MiB (`scripts/size_report.py`).

## Testing

See [TESTING.md](TESTING.md) for a 15-minute checklist with real AirPods.

## Troubleshooting

* **Run diagnostics** (*More → Run Diagnostics*, or `AirDops.exe --diagnose`)
  writes a report with device names only (no addresses or ids) that shows
  exactly what AirDops sees and decides.
* **"Couldn't fully block the AirPods mic"**: Windows refused to disable the
  hands-free device. Try running AirDops once as administrator, or do it permanently by
  hand: *Control Panel → Hardware and Sound → Devices and Printers → right-click
  AirPods → Properties → Services → untick "Handsfree Telephony"*.
* **Case shows "–"**: the AirPods only report the case level while a bud is
  in it. Put one bud in the open case for a few seconds; AirDops then keeps
  showing the level after you take it out.
* **Battery never shows**: open the case near the PC, check Bluetooth is on,
  try `ble_min_rssi: -80`.
* **Undo everything**: *More → Restore Windows Audio Settings*, or quit
  AirDops and run `AirDops.exe --restore`.

## Privacy and security

AirDops makes **no network connections**, has no telemetry, needs no account
and stores nothing outside `%APPDATA%\AirDops` and `%LOCALAPPDATA%\AirDops`
on your PC. See [SECURITY.md](SECURITY.md) for the details.

## Build from source

```powershell
git clone https://github.com/vinay443/AirDops.git
cd AirDops
powershell -ExecutionPolicy Bypass -File scripts\build.ps1   # -> dist\AirDops\AirDops.exe
```

Or run without building: `pip install -r requirements.txt`,
`python scripts\build_rnnoise.py` (needs a C compiler: LLVM clang or Visual
Studio Build Tools; it builds RNNoise from pinned Xiph source), then
`python -m airdops` from `src`.
Tests: `pip install -r requirements-dev.txt` then `python -m pytest`.

### How it works

```
src/airdops/
  core.py              engine: worker thread, BLE monitor, ear detection, actions
  controller.py        Media / Game / Call mode state machine, undo tracking (tested with fakes)
  audio/router.py      which endpoint is which (pure logic, tested)
  audio/endpoints.py   Windows Core Audio COM: list / set default / enable-disable
  audio/ducking.py     the "communications ducking" registry preference
  denoise/             RNNoise binding + realtime WASAPI pipeline + voice gate
  ble/advert.py        AirPods BLE proximity-message parser (tested)
  ble/scanner.py       background bleak scanner, nearest-AirPods filter
  ble/casecache.py     remembers the last case battery level (tested)
  audio/spatial.py     Windows Sonic on/off through WinRT
  earsense.py          in-ear -> pause/resume decisions (tested)
  media.py             Windows media-session pause/resume
  ui/                  Qt (PySide6) interface: panel, banner, tray, vector artwork
```

Regenerate the screenshots with
`QT_QPA_PLATFORM=offscreen python scripts/render_previews.py docs/screenshots`.

## License

MIT, see [LICENSE](LICENSE). Third-party components are listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). AirPods is a trademark of
Apple Inc.; this project is not affiliated with Apple.
