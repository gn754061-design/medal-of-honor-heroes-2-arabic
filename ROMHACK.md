# ROMHACK.md — Medal of Honor: Heroes 2 (PSP, USA ULUS-10310) Arabic Localization

## Target
- **Platform**: PlayStation Portable (PSP)
- **Title**: Medal of Honor: Heroes 2 (USA, `ULUS-10310`)
- **Base ISO**: `D:\moh\Medal of Honor - Heroes 2 (USA).iso` (1,226,768,384 bytes, CRC32 `51D20DBD`, SHA1 `8539EB68CAB24694B544C22E436F906AB9E21B86`)
- **Final Patched ISO**: `D:\moh_ar\build\moh_heroes2_ar.iso` (1,226,768,384 bytes, CRC32 `7661F610`, SHA256 `6bcbb02a5a9a3c4545078be00cd9e47068863a42b41496e2c8e701082508ce5e`)
- **Standard BPS1 Patch**: `D:\moh_ar\build\moh_heroes2_ar.bps` (527,407 bytes, Patch CRC32 `50714CFC`)

## Phase & Gate Status (All Proved)

| # | Phase | Status | Evidence |
|---|-------|--------|----------|
| 1 | `recon` | PASS | Mapped exact ISO offsets for `eng_us.loc` (`0x2CF88000`), `netcore/ENG_US.loc` (`0x2FA80000`), and all 13 text `.mfn` fonts (26 copies across `fonts/` and `fonts/backend/`). |
| 2 | `encoding` | PASS | `LOCH`/`LOCL` parser/rebuilder (`scripts/test_loc_roundtrip.py`) proved **100% byte-identical round-trip** on both `eng_us.loc` (2,032 entries, 1,974 non-empty) and `netcore/ENG_US.loc` (1,080 entries). |
| 3 | `accents` / `fonts` | PASS | Patched all 13 EA `FntM` (linear 4bpp) fonts in-place (zero expansion) with 127 Arabic contextual presentation forms (`U+FE80–U+FEFC`, `،`, `؟`), locked horizontal baseline, seamless cursive VWF advance widths, native outlines on outlined fonts, and sorted Unicode glyph tables. Verified live on `PPSSPP v1.20.4` (`qa_canary/05_title_screen.png`). |
| 4 | `space` | PASS | Full pointer-table rebuild (`LOCL`) eliminates per-string truncation. Final Arabic `eng_us.loc` is 112,324 bytes vs 136,664 bytes original (24,340 bytes free, 0 truncations). |
| 5 | `graphics` | SKIPPED | Title logo and static texture banners kept original by design; all in-game UI/HUD/menu text is rendered via `.mfn` fonts. |
| 6 | `glossary` | PASS | Unified military MSA glossary enforced across all 6 chunks (`GLOSSARY_SPEC.md`). |
| 7 | `translation` + `qa` + `patching` | PASS | All 1,974/1,974 non-empty strings translated cleanly to fluent MSA (0 control-code errors, 0 stray lowercase Latin letters, BiDi-safe control-code protection, logical pre-wrapping for multi-line Arabic). Verified visually on `PPSSPP v1.20.4` (`qa_final/` & `qa_final2/`). Standard FLIPS-compatible BPS1 patch created and round-trip verified to exact SHA256 match. |

## Notes / Scope
- `USRDIR/netcore/locale/ENG_US.loc` (EA online multiplayer backend strings — servers offline) is documented and round-trip verified, left untouched for v1.0.
- PSP OS system dialogs (e.g., Memory Stick Autosave prompt) are rendered by PSP firmware, not game `.loc` files.
