The current build entry is `python3 -m tools toolchain` (or the equivalent
`python3 -m tools.toolchain`). It configures the shared CMake project once
under its build lock and builds named targets together with Ninja.

The retired migration diagnostic `compare.py` is preserved at
[archive/tools/toolchain](../../archive/tools/toolchain/README.md). It has no
current caller; its historical source-copy and second-build comparisons are
outside the current build path.
