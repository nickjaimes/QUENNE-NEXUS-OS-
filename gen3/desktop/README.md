# GEN III BETA 5 — QUENNE NEXUS LINUX DESKTOP ENVIRONMENT
v0.3.0-beta.5 · 28 December 2026 · QUENNE Research Institute

A user-space desktop workspace prototype, not a replacement Linux session, window manager, display server, kernel or bootable OS. Beta 4's package integration and Beta 3's fusion pipeline are retained.

## Native Linux desktop
Requires Linux, Python 3.9+ and Tkinter with an existing graphical session. On Debian, install the distribution's python3-tk package if it is missing. From the repository root:

```sh
python3 gen3/desktop/desktop.py
```

Select APT/path-based apps or Flatpak, and explicitly launch one of ten curated desktop applications. Native apps must already be installed. The launcher passes fixed argument vectors without shell evaluation; no elevated permissions are requested. Launch requests are not proof that the external app reached a usable window. Tracked process count only covers child launcher processes.

Choose a directory explicitly for the read-only workspace. Navigate within the selected directory, and preview only regular .txt/.md/.log/.json/.csv files up to 64 KiB. Directory listing is capped at 500 entries; symlinks are omitted. This is a convenience boundary, not an OS sandbox against concurrent filesystem changes. No arbitrary file execution or modification is offered.

The native theme selector affects only the launcher and is session-local. Close the launcher without terminating apps. No actual native graphical application launch, VM boot or desktop GUI test was performed in the headless validation environment.

## Web desktop
[Public NEXUS lab](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/#desktop-workspace) provides browser-local notes, a file workspace, taskbar, window switching, theme and advisory resource preference. Notes and preferences are local to the browser and origin; clearing browser storage removes them. It cannot read the host filesystem, launch native apps or modify Linux settings. Software Center and fusion links navigate to the existing interactive panels. No background scheduler or physical accelerator is implemented.

## Validation and VM next steps
```sh
cd gen3/desktop
python3 -m unittest -v
```
Eight Python tests cover fixed launch commands (mocked), denied app/manager, missing executables, read-only file listing/path boundary and bounded text previews. Thirteen browser state assertions and existing Beta 4/Beta 3 tests passed locally. For native VM validation, use a disposable Debian VM with a graphical session, Python/Tkinter and a curated app installed; verify app launch, file navigation, settings, and clean shutdown. A bootable ISO and native desktop session integration remain future work.
