# Generic live function updates

One C++ adapter and one compiled C publication manager consume WK verdicts.
There are no Linux function names, function-specific drivers, or handwritten
argument lists in the framework. The first measured scope is the union of
WK's scheduler and BusyBox own-body admissions. [Results and limits](analysis.md)
and [per-function verdicts](data/functions.csv) distinguish preparation,
actual entry admission, execution, and differential failure.

`tools/componentizer/component_link/live_entry.cpp` accepts a compiled source
member and the execution kernel's BTF. It checks the logical source signature,
record layout, physical arguments and result against that entry, reconstructs
the compiler's scalar argument packets, then emits
one context adapter calling the unchanged compiled member. Its name comes
from the verdict table. Members stay ordinary subprograms. Existing native
imports retain their registered kfunc checks; unbound live storage refuses.
Already-lowered instruction descriptors must still name their actual execution-image
primitive; stale numeric bindings refuse. An optimized second compilation supplies
the candidate version.

`runtime/compiled/native_function.c` dispatches the same bind/update/remove
requests for every entry. The manager in this directory is C compiled by the
project pipeline into verified eBPF. Preparation owns both program descriptors;
`ebpfos_program_batch_take` transfers them to live-code ownership before
publication. Stale cleanup and close of the currently registered version
refuse. Existing L1 entry replacement changes the native function's entry and
waits for old callbacks before completing update/removal. Ordinary source
calls read no publication journal and perform no symbol lookup.

The C++ controller prepares ELF/BTF and transports cold requests. The existing
kernel callers execute the replacement; there is no private source test-run.
Python selects artifacts, builds, launches KVM guests and extracts reports.
The same BusyBox script runs for every function. Native and compiled arms boot
separately. A completed workload with no program calls receives no execution
or source differential credit. This is a bounded OS-observable differential,
not a proof for all function arguments.

Build the adapter with `build.py --tool-only --work WORK --out RAW --libbpf LIB`.
Run `prepare.py --verdict TABLE [--verdict TABLE] --units UNITS --tool TOOL
--btf EXECUTION_BTF --elf-plugin PLUGIN --field-tool FIELD_TOOL --work WORK
--out RAW`. An optional machine-generated `--unit-manifest` joins saved source
artifacts by symbol when their WK run uses different row IDs. Missing source
IR is reported; it is never replaced with a substitute body.

Preparation writes a common `live_limits.h`, sizing owned buffers from ELF
extents. Build the manager/controller with `build.py` using that same work
directory and its `--compiler-run`, `--btf`, `--elf-plugin`, `--features`,
`--asm-table` and `--libbpf` inputs. These storage sizes do not alter verifier
limits. Place the execution image at `WORK/image/arch/x86/boot/bzImage`.
`preflight.py` performs scoped, load-only KVM checks. `run.py --preflight
PREFLIGHT/results.json.gz --work WORK --out RAW` runs separate native/compiled
guests for the selected slice; `--start`/`--count` split larger cohorts.
`extract.py --reports PREPARATION/reports.json.gz --preflight
PREFLIGHT/results.json.gz --pair PAIRED_RAW --out CSV_DIRECTORY` reports
execution, differential failures, ownership checks and call distributions.
All raw guest output is compressed. See the analysis for the retained compiler,
image and source artifacts needed to reproduce this particular measurement.

This step updates code with unchanged layouts. It runs one replacement at a
time. Joint direct linking/publication of several components, source effect
ledgers and all-user layout migration remain separate runtime obligations.
