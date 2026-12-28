# GEN III BETA 4 — QUENNE NEXUS LINUX APPLICATION INTEGRATION
Version 0.3.0-beta.4 · 28 December 2026 · QUENNE Research Institute

Beta 4 adds a curated software catalog and local Linux command-line package integration without replacing the Beta 3 adaptive fusion engine. The public [Software Center](https://quenne-nexus-virtual-lab.lemonyhoop4.chatgpt.site/#software-center) filters applications and exports a browser-local, non-executable JSON installation plan. The site cannot access host package managers.

## Local Linux integration
On Debian with Python 3.9+, configured trusted APT repositories and optional Flatpak with a configured user Flathub remote:

```sh
python3 gen3/software_center/software_center.py list
python3 gen3/software_center/software_center.py status git
python3 gen3/software_center/software_center.py plan gimp
python3 gen3/software_center/software_center.py install gimp
python3 gen3/software_center/software_center.py plan gimp --manager flatpak
```

APT planning calls apt-get simulation; Flatpak planning prints the command without contacting the remote. Installation requires explicit INSTALL confirmation in an interactive terminal and preserves package-manager prompts. APT invokes sudo; Flatpak uses the user installation. Package availability depends on the distribution, release, configured repositories, and architecture. Review dependencies, permissions and source trust. No package is installed automatically by launching NEXUS. The catalog is deliberately limited; there is no arbitrary package input or shell evaluation. Flatpak isolation depends on the app's actual permissions.

## Scope
The browser and CLI share 12 curated entries, including photography, video, office, development and media. Advisory resource profiles are not measurements or enforced scheduling. No remote execution, browser-to-shell bridge, custom kernel, bootable ISO, AppImage/Wine support or physical accelerator execution is implemented in this milestone. Native install paths are unit-tested with mocks, not actual package transactions; graphical app startup and target distribution integration remain pending.

## Tests
```sh
cd gen3/software_center
python3 -m unittest -v
```
Run `node gen3/software_center/web/test-software.mjs` from the repository root. To serve the full static browser edition locally, run `python3 -m http.server 8080 --bind 127.0.0.1 --directory gen3/software_center/web` and open http://127.0.0.1:8080. Existing numerical tests remain unchanged. Local validation: 10 Python unit tests, 12 catalog assertions, 24 fusion parity cases and the existing individual engine tests passed; browser preview confirmed APT and Flatpak plan creation and a completed fusion run.
