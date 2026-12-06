# Bundled audio components

Studio calls two independent command-line programs included in its Windows executable.

- `studio-atrac9.exe` uses the encoder from [Visual-PS5, revision b6e0bae](https://github.com/RastaFairy/Visual-PS5/tree/b6e0bae339ef79e6c40ba3dd9b092ab4e6f2519d/toolchains/ps5-at9-converter). The encoder, its notices, license, and Studio's Windows adapter are under `toolchains/atrac9` in the source package. See `ATRAC9-GPL-3.0.txt` and `ATRAC9-NOTICES.md`.
- `studio-decode.exe` uses [PyAV 19.0.2](https://github.com/PyAV-Org/PyAV/tree/v19.0.2) with the FFmpeg 9.0.2 libraries in its Windows wheel. See `PyAV.txt` for the Python bindings and the [FFmpeg build and dependency sources](https://github.com/PyAV-Org/pyav-ffmpeg/tree/9.0.2-1) for the corresponding Windows libraries. The GPL-enabled FFmpeg distribution has its own license terms.

The Studio adapters and build commands are included in the source folder.
