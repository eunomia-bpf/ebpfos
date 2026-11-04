The compiler now exposes `python3 tools/compiler.py whole-kernel COMMAND`.
The six Python frontends are libraries at their existing paths; the build
recipe is a sourced shell function. The driver also forwards `split` and
`bpf-codegen` to explicitly supplied built tools. No C++ source is moved or
edited by ORGC. Existing callers use the driver.

Seven normalized implementations match the retained before source exactly.
The normalization removes only CLI guards, the optional main argument and
its parse_args forwarding. Seven CLI/build-argument comparisons match (the pre-existing invalid-access
frontend still refuses import because its old `run` module is absent); the
build-argument comparison records commands with a fake compiler and is not a
build. The real splitter built before and through the driver is byte-identical.
The existing function-unit test passes alias handling, single-body units,
closure retention, host differential outputs and BPF code generation. Three
new driver tests check parsing, library use, working directory, argument
boundaries and child status. These are host diagnostics, with zero new KVM
runs, verifier results or binding results.

[frozen.csv](frozen.csv) reports all three complete name lists. On the current
retained checkpoint, all 3,388 compiled members of the 3,707-name list, all
1,997 current names and all 1,465 historical names produce byte-identical ELF
objects through direct invocation and the driver. Every result also matches
the recorded object byte for byte; stdout, stderr and status match between
the paired invocations. The union contains 3,929 names (3,610 compiled), so
shared members are compiled once per invocation. The 319 saved earlier-stage
failures in the 3,707 list stay explicit: they are not rerun or credited as
new successes. This establishes final-stage routing equality, not a fresh
full-pipeline compilation or admission proof. The compiler recipe and C++
passes are unchanged; the other areas cite this common final-stage check.

Raw host logs, complete command comparisons and per-name extracts are under
`results/orgc-driver-20261027/`; retained before sources and frozen names are
under `/workspaces/ebpfos-orgc-inputs/`. Two initial attempts against the older
2026-10-26 checkpoint stopped at missing cached object and input bytes. Its
62 selected missing lowered units and 503 missing original objects prevent a
complete byte comparison there. The current 2026-10-27 checkpoint has every
selected input and object and supplies the completed comparison. The old
checkpoint's 348 recorded earlier-stage failures are separate from the
current checkpoint's 319. No missing artifact is treated as a compiler loss.
