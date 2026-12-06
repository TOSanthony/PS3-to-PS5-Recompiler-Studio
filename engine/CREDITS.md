# Credits and licenses

**Michele Media** created PS3 to PS5 Recompiler Studio and the [PS3 TO PS5 LLVM RPCS3 RECOMPILER](https://github.com/Michele-M-Media/PS3-TO-PS5-LLVM-RPCS3-RECOMPILER) project. Studio integrates the native runtime and builds on the core project's [dump and update tools](https://github.com/Michele-M-Media/PS3-TO-PS5-LLVM-RPCS3-RECOMPILER/tree/v0.5/tools).

**RPCS3 developers and contributors** provide the foundation for the PS3 runtime, PPU and SPU execution, RSX graphics, guest services, compatibility data, patches and documentation. The Studio icon derives from the RPCS3 logo. Thank you to the contributors and testers who maintain these resources. [RPCS3 source](https://github.com/RPCS3/rpcs3) · [Logo](assets/rpcs3.svg) · [Compatibility](https://rpcs3.net/compatibility) · [Wiki](https://wiki.rpcs3.net/)

## Runtime and graphics

- **LLVM**, **AsmJit** and **SoundTouch** — native compilation and audio processing. [LLVM license](native/licenses/LLVM-LICENSE.txt) · [AsmJit](https://github.com/asmjit/asmjit) · [SoundTouch](https://github.com/RPCS3/soundtouch)
- **mihawk-99**, **Mesa/RADV contributors**, **Khronos** and **volk contributors** — PS5 graphics port, Vulkan interfaces and driver work. [PS5 Mesa](https://github.com/mihawk-99/PS5_Mesa) · [PS5 Vulkan](https://github.com/mihawk-99/PS5_Vulkan) · [Notices](native/licenses)
- **Swordpdf** and **AMD FidelityFX contributors** — optional frame generation and shaders. [ps5-framegen](https://github.com/Swordpdf/ps5-framegen) · [Notices](assets/licenses/ps5-framegen)
- **ARMSX3 contributors** — inspiration for background SPU compilation. [Background compilation work](https://github.com/ARMSX2/ARMSX3/commit/ab79c1ecef2686acd065a59a31fe655e4758ca42)

## Preparation tools

- **BlackBearReloaded** — ps5-native-app-boilerplate, launcher container code, runtime module and ATRAC9 work. [Launcher sources](toolchains/launcher) · [Module notice](assets/licenses/Runtime-libc.txt)
- **RastaFairy**, **Alex Barney**, **PyAV** and **FFmpeg contributors** — ATRAC9 tables, encoder and audio decoding. [Audio sources and attribution](assets/licenses/Audio-components.md) · [Encoder notices](toolchains/atrac9/NOTICES.md)
- **13xforever and PS3 Disc Dumper contributors** — IRD format reference. [Parser](https://github.com/13xforever/ps3-disc-dumper/blob/4cda73a02fb10e64500b3f5f0254b66a6be66a45/IrdLibraryClient/IrdFormat/IrdParser.cs)
- **Microsoft DirectXTex**, **Python**, **Tcl/Tk**, **Pillow**, **PyInstaller**, **PyYAML**, **PyCryptodome** and **zlib** contributors. [Component licenses](assets/licenses) · [zlib](toolchains/launcher/zlib/LICENSE)

See the [project license](LICENSE). Individual components retain their own copyright notices and licenses. Studio is independent of the RPCS3 team and Sony Interactive Entertainment.
