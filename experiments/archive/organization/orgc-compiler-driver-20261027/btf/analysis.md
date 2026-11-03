`python3 tools/compiler.py btf COMMAND` replaces the standalone host
frontends in this area. Modules keep their original paths and APIs; build
recipes become sourced shell functions. [Implementation comparisons](implementation.csv)
cover 3 moved implementations; [command comparisons](commands.csv) cover
3 original/new CLI help, recorded compiler arguments or shell syntax checks.
Python normalization changes only entry dispatch and equivalent driver call
sites. Shell normalization changes only the wrapper and, for compatibility
builders, the delegation to the same shared library. Compiler argument
recordings use fake compilers and are not build or execution results.

All three root build recipes produce identical compiler argument lists. Their manifests refer to the existing recipe paths, so the driver resolves that path before running the shell. No BTF/source-return compiler source changes.

The [common frozen comparison](../whole-kernel/frozen.csv) covers all
3,707 old, 1,997 current and 1,465 historical names at the saved final compiler
stage. All available compiled outputs (3,388/1,997/1,465) match both direct
invocation and the recorded ELF bytes; zero changed outputs. The old list's
319 saved earlier-stage failures are explicit and were not rerun. This is
routing equivalence, not new full-pipeline compilation, admission or binding
evidence. C++ compiler sources and recipes are unchanged by ORGC.

Raw diagnostics remain under `results/orgc-driver-20261027/`; this analysis
and the CSV extracts cite those host checks. No new KVM execution is claimed.
