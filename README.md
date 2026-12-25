# flipper-fleet-kit

A Flipper Zero ("the zipper") loadout and host-side toolkit for **testing, metrics,
and troubleshooting your own lab fleet** — reading your own Sub-GHz sensors, driving
serial consoles on your own nodes over GPIO/UART, and pulling capture files off the
Flipper into a tidy, provenance-tracked archive.

![Sensors and a stuck machine reach the laptop through the Flipper](docs/how-it-fits.svg)

When a machine drops off the network, SSH cannot help you. A Flipper can still open its
serial console through three wires. It can also log the small radio sensors around your home.

> **Scope / authorized use.** Everything here is for devices and radio links **you
> own or are explicitly authorized to test**. Sub-GHz capture, RFID/NFC reads, and
> packet capture are legal to do on your own equipment and your own network; doing
> them against other people's devices or networks is not. This kit deliberately ships
> **no** attack tooling (no deauth, no replay-against-third-parties, no credential
> capture) — it is a diagnostics and telemetry kit.

## Why this exists

The fleet already has host-side network tooling (Omada scripts, `wifi_analyzer.py`,
`network_auditor.py`). Those see the *IP* layer. The Flipper sees the layer *below*
that the fleet is otherwise blind to:

| Flipper capability | Fleet use |
| --- | --- |
| Sub-GHz (300–928 MHz) | Log your own 433/915 MHz IoT sensors (temp, door, leak, PIR) as metrics |
| GPIO / UART bridge | USB-serial console into a wedged node or switch when SSH is down |
| Infrared | Power-cycle / drive lab displays & AV during runbooks |
| 125 kHz RFID / 13.56 MHz NFC | Inventory your own access fobs/tags; door-node testing |
| iButton | Read your own 1-Wire keys |
| USB (CDC serial) | Host pulls captures & telemetry off the Flipper CLI |

## Layout

```
flipper-fleet-kit/
├── README.md                 # this file (public-safe)
├── LICENSE                   # MIT
├── PUBLIC_RELEASE.md         # how to publish to GitHub/Reddit safely
├── .gitignore                # keeps captures + real node data OUT of git
├── docs/
│   ├── 00-research-flipper-fleet.md   # capability research + design
│   ├── 01-loadout.md                  # what to put on the SD card
│   ├── 02-integration-with-fleet-core.md
│   ├── 03-tools-to-have-ready.md      # what to install and pack beforehand
│   └── 04-rescue-console.md           # three wires into a stuck machine
├── loadout/
│   └── loadout.manifest.json          # declarative SD-card loadout
├── collectors/               # host-side Python (talks to Flipper over USB serial)
│   ├── flipper_cli.py        # thin Flipper CLI client (pyserial)
│   ├── pull_captures.py      # copy captures off the Flipper, each one checked
│   ├── check_ready.py        # battery, SD card and apps: is it ready?
│   └── README.md
├── catalog/
│   └── QUARANTINE.md         # same secret-scrubbing discipline as fleet-core
├── tests/                    # run without a Flipper
├── scripts/
│   ├── quarantine_check.sh   # pre-publish gate: fails if secrets/captures leak
│   └── export-public.sh      # produce a sanitized tree for public sharing
├── local/                    # GIT-IGNORED: your real node targets live here
│   └── EXAMPLE.targets.json  # the one committed, scrubbed example
└── captures/                 # GIT-IGNORED: raw captures never enter git
```

## Quick start

```bash
# 0. once: set up Python's serial library
python3 -m venv .venv && .venv/bin/pip install pyserial

# 1. plug the Flipper in, close qFlipper, and see if it is ready
.venv/bin/python collectors/check_ready.py

# 2. copy captures into the quarantined captures/ folder
.venv/bin/python collectors/pull_captures.py --src /ext/subghz --kind subghz

# 3. before you ever share this repo publicly, run the gate:
scripts/quarantine_check.sh
```

**Something already broken?** Go to [the rescue console](docs/04-rescue-console.md).
**Packing a kit?** See [tools to have ready](docs/03-tools-to-have-ready.md).

> **Used this kit before 25 December 2026?** Older copies saved a `Size:` line at the top of
> every file and could cut long ones short. Copy those files again from your Flipper.

## Quarantine

This repo is built **public-first**: real IPs, MACs, fob IDs, and raw captures never
enter version control. They live in `local/` and `captures/`, both git-ignored. The
`scripts/quarantine_check.sh` gate greps the tracked tree for secret-shaped strings
and refuses to pass if any slipped in — run it before any public push. See
`catalog/QUARANTINE.md`.

## What has been tested

| Part | State |
| --- | --- |
| Scripts start and show their help | Checked 2026-12-25 |
| The privacy gate passes on this repo | Checked 2026-12-25 |
| Copying, checking and the readiness report | 12 tests pass against a pretend Flipper built from the official firmware source, 1.5.1 |
| Reading files from a real Flipper | **Not confirmed in this repo.** Reports are welcome in Issues |

## Related projects

- [Seravo-0 / Sapor](https://github.com/cy-studios-redleaf/project-25-26-seravo-0-sapor): the local AI that watches a home network. This kit is one of its tools.
- [RJ45 client link](https://github.com/cy-studios-redleaf/rj45-client-link): try a direct cable first. If the machine does not answer that either, use the serial console here.

MIT licence. Flipper Zero is a trademark of its owner, and this project is not endorsed by them.
