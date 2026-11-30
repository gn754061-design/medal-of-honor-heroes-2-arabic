![Banner](screenshots/repo_banner.png)

# Medal of Honor: Heroes 2 (PSP) — Arabic Localization (التعريب الكامل)

[![Status](https://img.shields.io/badge/Status-Complete-brightgreen.svg)]()
[![Platform](https://img.shields.io/badge/Platform-PSP-informational.svg)]()
[![Language: Arabic](https://img.shields.io/badge/Language-Arabic%20%D8%A7%D9%84%D8%B9%D8%B1%D8%A8%D9%8A%D8%A9-gold.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Complete Arabic fan localization, custom EA `FntM` Arabic font pipeline (13 fonts), `LOCH`/`LOCL` binary locale rebuilder, and verified FLIPS-compatible **BPS1** patch for **Medal of Honor: Heroes 2 (PSP, USA — `ULUS-10310`)**.

> **Patch only — NO copyrighted ROM/ISO data is included in this repository.**

## Screenshots (`PPSSPP v1.20.4`)

| Main Menu | Difficulty Select |
|---|---|
| ![Main Menu](screenshots/05_title_screen.png) | ![Difficulty Select](screenshots/07_profile.png) |

## Features
- **1,974 / 1,974 non-empty strings translated** from `USRDIR/locale/eng_us.loc` into fluent Modern Standard Arabic (MSA) with unified military terminology.
- **13 EA `FntM` (linear 4bpp) fonts patched in-place (zero expansion)** across both `USRDIR/fonts/` and `USRDIR/fonts/backend/` (26 files total) with 127 contextual Arabic presentation forms (`U+FE80–U+FEFC`, `،`, `؟`), locked baseline, seamless cursive VWF advance widths, and native outlines.
- **0 control-code errors** and **0 string truncations** — full `LOCH`/`LOCL` pointer table rebuild (`112,324` bytes vs `136,664` bytes original).
- **BiDi-safe control-code protection** and logical pre-wrapping for multi-line Arabic descriptions.
- **Standard FLIPS-compatible BPS1 patch** (`patch/moh_heroes2_ar.bps`) verified to exact SHA256 reproducibility.

## Patch Information & Checksums

| Item | Value |
|---|---|
| Target ROM | `Medal of Honor - Heroes 2 (USA).iso` (`ULUS-10310`) |
| Base ROM Size | `1,226,768,384` bytes |
| Base ROM SHA1 | `8539EB68CAB24694B544C22E436F906AB9E21B86` |
| Base ROM CRC32 | `51D20DBD` |
| Patched ISO SHA256 | `6bcbb02a5a9a3c4545078be00cd9e47068863a42b41496e2c8e701082508ce5e` |
| Patched ISO CRC32 | `7661F610` |
| BPS1 Patch CRC32 | `50714CFC` (`527,407` bytes) |

## How to Apply the Patch

### Option 1: FLIPS (Recommended)
1. Download [FLIPS](https://github.com/Alcaro/Flips/releases).
2. Click **Apply Patch**, select `patch/moh_heroes2_ar.bps`, and select your clean USA ISO (`CRC32: 51D20DBD`).
3. Save the output as `Medal of Honor - Heroes 2 (USA) (Arabic).iso`.

### Option 2: Python (Cross-Platform)
```bash
python scripts/real_bps.py apply patch/moh_heroes2_ar.bps "Medal of Honor - Heroes 2 (USA).iso" "Medal of Honor - Heroes 2 (USA) (Arabic).iso"
```

## Repository Contents
- `patch/moh_heroes2_ar.bps` — Verified FLIPS-compatible BPS1 patch.
- `translation/translations_ar_final.jsonl` — Complete 1,974-entry Arabic translation catalog.
- `scripts/` — Full build, font patching, LOC round-trip, PPSSPP QA, and BPS1 tooling.
- `screenshots/` — Native PPSSPP v1.20.4 visual QA captures.
- `ROMHACK.md` & `GLOSSARY_SPEC.md` — Gate verification log and military glossary.
