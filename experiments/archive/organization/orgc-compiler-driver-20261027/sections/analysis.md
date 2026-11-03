`python3 tools/compiler.py sections COMMAND` replaces the standalone host
frontends in this area. Modules keep their original paths and APIs; build
recipes become sourced shell functions. [Implementation comparisons](implementation.csv)
cover 1 moved implementations; [command comparisons](commands.csv) cover
1 original/new CLI help, recorded compiler arguments or shell syntax checks.
Python normalization changes only entry dispatch and equivalent driver call
sites. Shell normalization changes only the wrapper and, for compatibility
builders, the delegation to the same shared library. Compiler argument
recordings use fake compilers and are not build or execution results.

The capture function retains its complete body, including the guest-package launcher already committed by WK. The retained before copy for this area is refreshed from that pre-move committed source. Shell syntax passes; no KVM guest is started or execution result claimed.

The [common frozen comparison](../whole-kernel/frozen.csv) covers all
3,707 old, 1,997 current and 1,465 historical names at the saved final compiler
stage. All available compiled outputs (3,388/1,997/1,465) match both direct
invocation and the recorded ELF bytes; zero changed outputs. The old list's
319 saved earlier-stage failures are explicit and were not rerun. This is
routing equivalence, not new full-pipeline compilation, admission or binding
evidence. C++ compiler sources and recipes are unchanged by ORGC.

Raw diagnostics remain under `results/orgc-driver-20261027/`; this analysis
and the CSV extracts cite those host checks. No new KVM execution is claimed.
