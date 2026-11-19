# Retired baseline build and guest handlers

These five Python sources moved from `tools/eval/baselines/` on 2026-11-19,
preserving their bytes from `f2c0c00347`. The command registry already exposed
only `baseline summary`; these build/replay/guest handlers had no registered
command or tracked Python caller. Historical reporter-name config entries
still name `calls`, `tty` and `sched_ext`, so those three live modules keep
their original report functions. The removed `replay` and `sched_ext_switch`
modules contain no separate report function.

This archive preserves the original source context and relative-root
assumptions, not relocated runnable commands. No historical builder, source
copy, second image, compiler or guest was run during the move. All raw,
configs, and C/C++ fixtures stay; the live pointer is
[tools/eval/baselines/README.md](../../../../tools/eval/baselines/README.md).
