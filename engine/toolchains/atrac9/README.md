# Offline ATRAC9 encoder for Recompiler Studio

This folder vendors the ATRAC9 encoder and SND0 writer from [Visual-PS5, revision b6e0bae](https://github.com/RastaFairy/Visual-PS5/tree/b6e0bae339ef79e6c40ba3dd9b092ab4e6f2519d/toolchains/ps5-at9-converter). That copy is based on PSGFX commit `5ee7aa9e7d91c9f518322847d13a6bda5ba97837`. Recompiler Studio builds it with its own Windows command-line adapter.

The encoder is a C++ port of BlackBearReloaded's `ps5-at9-converter` v0.1.0 (original revision `65be0a1`), as recorded in `NOTICES.md`. It emits the PS5 selection-music `RIFF/WAVE ATRAC9` profile. The table data is derived from LibAtrac9 (MIT).

The encoder and CLI adapter are GPL-3.0-or-later, packaged as a separate Windows executable. See `LICENSE` and `NOTICES.md`.

## Offline runtime

Run `build-media.ps1` from the Studio source folder to rebuild it. The adapter takes the canonical WAV produced by Studio and writes 48 kHz stereo ATRAC9 at 144 kb/s with a whole-track loop. The SND0 writer enforces the 2 MiB file limit.
