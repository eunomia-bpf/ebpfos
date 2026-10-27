`python3 tools/compiler.py effects COMMAND` replaces the standalone host
frontends in this area. Modules keep their original paths and APIs; build
recipes become sourced shell functions. [Implementation comparisons](implementation.csv)
cover 10 moved implementations; [command comparisons](commands.csv) cover
10 original/new CLI help, recorded compiler arguments or shell syntax checks.
Python normalization changes only entry dispatch and equivalent driver call
sites. Shell normalization changes only the wrapper and, for compatibility
builders, the delegation to the same shared library. Compiler argument
recordings use fake compilers and are not build or execution results.

The existing image test passes 37 controls and the field-hint test passes 40. Replaying the existing shared-effects report config reproduces its committed results.csv byte for byte: 100 retained controls and ten unchanged outputs. Its two original raw archives were restored without overwriting existing files. The first report attempt stopped at a missing archived table; restoring the two retained archives supplies the completed check. No U C++ implementation or pending source-test hunk is committed.

The [common frozen comparison](../whole-kernel/frozen.csv) covers all
3,707 old, 1,997 current and 1,465 historical names at the saved final compiler
stage. All available compiled outputs (3,388/1,997/1,465) match both direct
invocation and the recorded ELF bytes; zero changed outputs. The old list's
319 saved earlier-stage failures are explicit and were not rerun. This is
routing equivalence, not new full-pipeline compilation, admission or binding
evidence. C++ compiler sources and recipes are unchanged by ORGC.

Raw diagnostics remain under `results/orgc-driver-20261027/`; this analysis
and the CSV extracts cite those host checks. No new KVM execution is claimed.

Source-bundle consumers now retain `tools/compiler.py` and command manifests.
Explicit old-source invocations use the original scripts when that area
predates the driver. The copied current study producer includes a host command
adapter and its separate catalog, without altering the saved compiler's public
interfaces or C++ sources. Four driver controls and two source-bundle tests pass,
including complete source archive/readback and old or partly converted
snapshots. The snapshot tests compile no kernel code and launch no guest.
