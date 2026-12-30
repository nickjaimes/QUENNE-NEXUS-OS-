# QUENNE NEXUS OS — Unified Application Ecosystem Phase II
Development source · 31 December 2026

The public catalog is a dynamically refreshable repository discovery layer, not the official numbered application register. It includes stable GitHub repository IDs and recognizes added, renamed and no-longer-listed repositories. The bundled snapshot is the offline fallback. Open the desktop launcher for an automatic refresh when cache is older than one hour, or click Sync with GitHub for a manual refresh. Sync fetches the public account's repository pages without credentials and only commits the local cache after a complete validated response. Failed requests retain the last known catalog. GitHub pagination is not transactional: concurrent account changes can affect a scan; duplicate records abort it. The 100-page safety cap is not an application count limit; larger scans need a revised strategy. Private repositories are not discovered, and no source is executed or installed automatically. Catalog changes are not application approvals or compatibility certificates.

## Run on Linux
```sh
python3 gen3/application_center/center.py
python3 -m unittest discover -s gen3/application_center -v
```
The live-image preparation recipe stages the launcher and its sync module. A fresh ISO build and boot test remain necessary. Native browser launching requires a graphical desktop; online discovery requires connectivity to api.github.com. The web implementation uses the same unauthenticated public API, browser-local cache, pagination and fallback. GitHub may rate-limit or block requests. Native cache is stored in the user's XDG cache directory; browser cache is local to the browser. Neither writes to GitHub.

For the institutional application register, reconcile repository IDs and official application numbers independently with MUSE when available. No fixed 187 limit is imposed.
