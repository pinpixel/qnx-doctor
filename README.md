# qnx-doctor — a host-side doctor for QNX 8.0 projects

Built for the **QNX Global Hackathon** (Developer Tooling & Host Tools category).
QNX 8.0 is free for non-commercial use via QNX Everywhere, and no target
hardware is required (QEMU / Raspberry Pi 5) — but the first hours on a new
real-time OS are usually lost to silent traps: blocking calls inside an ISR,
missing `ThreadCtl(_NTO_TCTL_IO)`, mutexes without priority inheritance,
busy-wait loops that starve the priority scheduler, and IFS buildfiles that
cannot boot. qnx-doctor catches those on your **host** (Linux/macOS/Windows,
pure Python 3.10+, zero dependencies) before you ever flash an image.

## What it does
- **`scan <project>`** — detects genuine QNX evidence (Neutrino headers/APIs,
  `qcc` toolchains, IFS buildfiles), runs 7 real-time lint rules
  (QNX001–QNX007) + 5 IFS buildfile checks (IFS001–IFS005), and reports a
  real-time hygiene score with a concrete fix for every finding.
  `--json` for CI, `--html report.html` for a shareable dashboard.
  Exit code 1 when error-severity findings exist (CI gate).
- **`scaffold <name>`** — generates a correct-by-construction QNX 8.0 app:
  periodic timer → pulse sigevent → `MsgReceive` loop, pulses distinguished
  from client messages, `ThreadCtl` up front, `qcc` Makefile
  (`gcc_ntoaarch64le`), and an `mkifs` buildfile sketch.
- **Examples**: `examples/sensor-hub` (clean, scores 100/100) and
  `examples/bad-realtime` (ISR printf/malloc, no ThreadCtl, priority-inversion
  mutex, busy-wait — scores 45/100 with 5 findings).

## Quick start
```bash
python3 -m qnx_doctor scan examples/bad-realtime
python3 -m qnx_doctor scan examples/sensor-hub --html report.html
python3 -m qnx_doctor scaffold my-app --out /tmp
python3 -m pytest tests -q        # 3 tests
```

## Building the scaffolded app on QNX 8.0
1. Get QNX SDP 8.0 free (non-commercial) from QNX Everywhere: https://qnx.software
2. `source ~/qnx800/qnxsdp-env.sh` (adjust to your install path)
3. `cd my-app && make` → run on QEMU (`qemu-system-aarch64`) or Raspberry Pi 5.

## Honest limitations
- The lint rules are documented heuristics, not a compiler: they flag code
  for human review and can false-positive/negative (e.g. ISR detection is
  name-based). They complement, not replace, `qcc` warnings and testing on target.
- This repository was developed and tested on a Linux host without a QNX SDP
  install; the scaffold/example C code follows the documented QNX 8.0 APIs
  (`ChannelCreate`, `MsgReceive`, `TimerCreate`, pulses) but has **not** been
  compiled with `qcc` or run on QEMU by the author yet. The host tool itself
  is fully tested (see `tests/`).

## Why QNX
Timing guarantees are QNX's whole point — which makes real-time hygiene
(blocking in ISRs, priority inversion, busy-waits) the difference between a
demo and a product in automotive/robotics/medical. qnx-doctor encodes those
rules where developers actually are: on the host, in CI, before boot.

MIT licensed. PIN MEDIA.
