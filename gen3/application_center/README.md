# QUENNE NEXUS Application Center
Source candidate · 31 December 2026

Search the public GitHub directory and published public web app launchers in a native Tkinter window. The bundled metadata is a dated snapshot, not a live GitHub feed or compatibility certification. Private entries are excluded. Repository entries may be documents, experiments or software, and must not be counted as application releases.

In a Linux desktop with Python 3 and Tkinter installed:
```sh
python3 gen3/application_center/center.py
python3 -m unittest discover -s gen3/application_center -v
```
The live-build recipe includes the launcher as an XFCE application menu entry on the next build. No app source is downloaded or run by the launcher. Native package installation is handled separately by the existing Software Center, after dependency, license, integrity and compatibility review. The official numbered application register still needs one-to-one reconciliation before claiming full integration. No new ISO or boot certification is implied.
