# IP_PAPI

[![CI](https://github.com/zaiddan27/devasc-ip-address-app/actions/workflows/ci.yml/badge.svg)](https://github.com/zaiddan27/devasc-ip-address-app/actions/workflows/ci.yml)

A menu-driven Python command-line tool that shows a computer's current **public IPv4 and IPv6 addresses**, with details about them, and gives network technicians quick IP tools in one place.

Built by team **NEVER GROW OLD** for DevNet Associate (DEVASC) Project Activity 3: Social Coding. Project Activity 4 adds a map view and automated testing with CI/CD.

## Features

| Menu # | Feature | Module | Owner |
|---|---------|--------|-------|
| 1 | My public IP: this computer's public IPv4 and IPv6 (with a clear message when the network has no IPv6), plus ISP/ASN/country/region/city/timezone | `ip_info.py` | Jerome |
| 2 | Look up an IP or domain: paste any IP address, domain name or URL and get the same provider details | `lookup.py` | John Patrick |
| 3 | Classify an IP address: Public / Private / Loopback / Link-local / Multicast / Reserved / Unspecified, offline | `subnet_tools.py` | Francis |
| 4 | Subnet calculator: network, netmask, wildcard, broadcast, usable host range from CIDR notation, offline | `subnet_tools.py` | Francis |
| 5 | Export the last result to JSON or CSV | `ui.py` | Elijah |
| 6 | Show an IP on a map: marker, approximate circle, distance from you. Opens a map page in your browser (PA4) | `lookup.py`, `geo.py`, `map_view.py` | John Patrick, Francis, Elijah |

## APIs used

All free, no API key needed - and all have limits worth knowing about:

- [ipify](https://www.ipify.org/): `https://api.ipify.org` (IPv4), `https://api6.ipify.org` (IPv6). If the computer's network has no IPv6 connectivity, the app shows **"not available on this network"** instead of an error.
- [ipapi.co](https://ipapi.co/): `https://ipapi.co/json/` and `https://ipapi.co/<ip>/json/`. Tried first. Free tier is limited to **1,000 requests/day** per IP.
- [ip-api.com](https://ip-api.com/): `http://ip-api.com/json/<ip>`. Fallback used when ipapi.co fails or is rate-limited. Free tier is **HTTP only (no HTTPS) and non-commercial use only**.

Every lookup result includes a `Source` field so you can see which provider actually answered.

## Setup and run

Requires Python 3.10 or newer.

```bash
git clone https://github.com/zaiddan27/devasc-ip-address-app.git
cd devasc-ip-address-app

# optional: keep dependencies in a virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # macOS/Linux

pip install -r requirements.txt
python main.py
```

## Desktop window (GUI)

IP_PAPI also has a desktop window with the same features (including the map): a sidebar menu, an input box with an example filled in, the result as a label/value list, a network-bits gauge for subnets, and Save as JSON / Save as CSV buttons. Results that have coordinates also get a **Show on map** button.

- **No install (Windows):** download `IP_PAPI.exe` from the repository's [Releases](https://github.com/zaiddan27/devasc-ip-address-app/releases) page and double-click it.
- **From the code:** `python gui.py` (Tkinter comes with Python, so nothing extra to install).
- **Keyboard:** Ctrl+1 to Ctrl+6 switch features, Enter runs the current one.

The window calls the same modules as the terminal app, so every result matches. To rebuild the `.exe` yourself:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name IP_PAPI gui.py
# the app is written to dist/IP_PAPI.exe
```

## Using the menu

```
=== DevASC IP Address App ===
  1. My public IP
  2. Look up an IP or domain
  3. Classify an IP address
  4. Subnet calculator
  5. Export last result
  6. Show an IP on a map
  0. Exit
Choose an option:
```

### 1. My public IP

Shows this computer's own public address and provider details - no input needed.

```
Choose an option: 1

--- My public IP ---
IPv4             203.0.113.42
IPv6             not available on this network
IP               203.0.113.42
ISP              Example Broadband Co.
ASN              AS64500
Country          Philippines
Country code     PH
Region           Metro Manila
City             Manila
Timezone         Asia/Manila
Source           ipapi.co
```

### 2. Look up an IP or domain

Accepts a plain IP, a domain name, or a pasted URL (the scheme, path and port are stripped automatically). Example with Google's public DNS resolver:

```
Choose an option: 2
Enter an IP address or domain: 8.8.8.8

--- Lookup: 8.8.8.8 ---
Query            8.8.8.8
IP               8.8.8.8
ISP              Google LLC
ASN              AS15169
Country          United States
Country code     US
Region           California
City             Mountain View
Timezone         America/Los_Angeles
Source           ipapi.co
```

Private, loopback, link-local, reserved, multicast, unspecified and CGNAT (`100.64.0.0/10`) addresses are never sent to the lookup APIs - there's nothing public to report, so you get a note instead:

```
Enter an IP address or domain: 10.0.0.5

--- Lookup: 10.0.0.5 ---
Query            10.0.0.5
IP               10.0.0.5
Note             Private address - no public provider details
```

### 3. Classify an IP address

Offline - works without internet.

```
Choose an option: 3
Enter an IP address: 10.0.0.5

--- Address: 10.0.0.5 ---
Address          10.0.0.5
Version          IPv4
Type             Private
```

### 4. Subnet calculator

Offline. Accepts CIDR notation, including addresses with host bits set (e.g. `192.168.10.5/26` is treated as network `192.168.10.0/26`).

```
Choose an option: 4
Enter a network in CIDR notation (e.g. 192.168.10.0/26): 192.168.10.0/26

--- Subnet: 192.168.10.0/26 ---
Network          192.168.10.0
Version          IPv4
Prefix length    26
Netmask          255.255.255.192
Wildcard         0.0.0.63
Broadcast        192.168.10.63
First host       192.168.10.1
Last host        192.168.10.62
Usable hosts     62
Total addresses  64
```

### 5. Export last result

Exports whichever result (1-4) you looked at most recently.

```
Choose an option: 5
Format (json/csv): json
Saved to exports/result_20261115_143000.json
```

### 6. Show an IP on a map

See [Show an IP on a map](#show-an-ip-on-a-map) below.

Exported files go to the `exports/` folder in the project root (created automatically on first export). Pass no path and the app names the file `result_<timestamp>.json` or `.csv` for you.

## Show an IP on a map

**CLI:** choose option 6. Type an IP, a domain or a URL, or leave it blank for your own public IP. The app saves an HTML page and opens it in your browser.

**GUI:** pick "6 Map an IP or domain" (Ctrl+6). Or run any lookup that returns coordinates and click **Show on map**.

The map page shows:

- a marker at the IP's location
- an approximate circle around it
- the distance from you (only when you map someone else's IP)
- an info card: IP, location, ISP, coordinates and data source

If the page cannot load the map (no JavaScript or WebGL), it still has an "Open in OpenStreetMap" link.

**Accuracy.** IP geolocation is city-level at best. It shows where the provider thinks the network is, not a street address. The circle radius is our own rough estimate, not measured by the provider: 25 km when a city is known, 100 km for a region, 500 km for a country, 1000 km otherwise.

**Privacy.**

- The map page loads the MapLibre library and the map tiles from the internet.
- The coordinates stay in the local HTML file. The tile server can still see which map area your browser asks for, as with any web map.
- Your own location is looked up only when you map someone else's IP, to show the distance.

**Why OpenFreeMap and not OpenStreetMap tiles?** The OpenStreetMap tile policy requires a Referer header. A page opened from your disk does not send one. OpenFreeMap (the "liberty" style) needs no API key and works from a local file. The map library is MapLibre GL JS 5.24.1, loaded from unpkg with an integrity (SRI) hash. The page also sets a Content-Security-Policy, and all provider text is escaped.

**Where files go.** `exports/maps/map_<ip>_<timestamp>.html`. The folder is created on first use.

## Automated testing and CI/CD

- Every push and pull request runs `ruff` (lint) and `pytest` on Ubuntu and Windows, with Python 3.11 and 3.13.
- Coverage must stay at or above the floor, or the build fails.
- `ci-passed` is the one check that must be green before a merge.
- Builds of `main` make `IP_PAPI.exe` as a downloadable artifact. Version tags publish it as a release.
- Full details, merge gate setup and tool comparison: [`docs/CI_CD.md`](docs/CI_CD.md). The test list is in [`docs/TEST_CASES.md`](docs/TEST_CASES.md).

Run the same checks locally:

```bash
pip install -r requirements-dev.txt
ruff check .
pytest --cov=.
```

## Project structure

```
main.py           Terminal menu that ties the features together
gui.py            Desktop window (Tkinter) for the same features
ip_info.py        Public IP detection and provider details (REST APIs)
lookup.py         Look up any IP address or domain name; locate() for the map
geo.py            Offline coordinate checks, distance, accuracy radius, zoom
map_view.py       Builds, saves and opens the standalone HTML map page
subnet_tools.py   Offline IP classification and subnet calculator (ipaddress module)
ui.py             Tables, colours, JSON/CSV export
requirements.txt  Runtime packages (requests, rich)
requirements-dev.txt  Adds pytest and pytest-cov, for running the test suite
docs/CI_CD.md        CI/CD pipeline, merge gate and releases
docs/TEST_CASES.md    Test inventory and manual demo checklist
docs/INTERFACES.md    The contract between modules - read this before changing one
tests/            pytest suite, one file per module, fully offline (mocked)
exports/          Created on first export; not committed to git
```

Each module's functions are documented in `docs/INTERFACES.md`, the binding contract the team agreed on so everyone could build their module in parallel without waiting on the others.

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The whole suite runs offline: every module's tests mock its HTTP calls (or, for `lookup.py`, DNS resolution too) with `unittest.mock`, so `pytest` never needs internet access and never calls a real API.

### Continuous integration

A GitHub Actions workflow runs lint and `pytest` automatically on every push and every pull request, so a broken test is caught before it reaches `main`. See [`docs/CI_CD.md`](docs/CI_CD.md).

## How we work (GitHub workflow)

1. **Never commit straight to `main`.** `main` always holds working code.
2. Create your branch from the latest `main`:
   ```bash
   git checkout main
   git pull
   git checkout -b feature/<your-feature>
   ```
   Branches: `feature/ip-info` (Jerome), `feature/ui-output` (Elijah), `feature/subnet-tools` (Francis), `feature/lookup` (John Patrick), `docs/readme`.
3. Commit small changes with clear messages, then push: `git push -u origin feature/<your-feature>`.
4. Open a **pull request** into `main` describing what changed and how to test it.
5. At least **one other member reviews** and approves it. The Scrum leader merges it.
6. Merge conflict? Pull the latest `main` into your branch, fix the conflict, push again.

## Adding a new feature (for future teams)

1. Read [`docs/INTERFACES.md`](docs/INTERFACES.md) first - it's the contract the current modules depend on. Don't change an existing function's name, arguments, return shape or error type without the team agreeing, since `main.py` and other modules rely on them.
2. Create a new module, e.g. `my_feature.py`, with functions that return plain dictionaries (string keys, in the order you want them displayed).
3. Display results with `ui.show_table()` so output stays consistent, and add a corresponding entry to `docs/INTERFACES.md`.
4. Add a menu entry in `main.py`.
5. Add `tests/test_my_feature.py` that mocks any network calls.
6. Document it in this README and open a pull request.

## Backlog (Project Activity 4)

- Web version (the desktop window is done: see "Desktop window (GUI)")
- ~~Show the IP's approximate location on a map~~ (done in PA4: see "Show an IP on a map")
- Batch lookup from a file of IPs
- Reverse DNS, ping latency and traceroute
- Lookup history, to re-open and re-export earlier results

## Team

| Member | Role | PA4 map work |
|--------|------|--------------|
| Jerome N. Ancheta | Facilitator / Scrum leader, IP detection and details | Coordinates from the providers, CI/CD, GUI map button |
| Elijah M. Dela Vega | Recorder, UI and output | Map page (`map_view.py`), menu option 6 |
| Francis Iñigo B. Torres | Network tools | `geo.py` (coordinate checks, distance, radius, zoom) |
| John Patrick SD. Naborte | Lookup feature, testing and documentation | `locate()`, test plan, docs |
