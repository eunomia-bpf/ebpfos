ORGC replaces 81 standalone host frontends with `python3 tools/compiler.py
AREA COMMAND`: 45 Python libraries and 36 sourced shell recipes in 16 areas.
Two existing executable stages are also exposed through explicit executable
paths. Each area has a separate `ORGC: ` commit and an analysis/config/CSV
record. Existing consumers and current command examples use the driver;
Python and shell implementations keep their paths. The guest workload script
is an unchanged fixture, outside the host command surface. No C++ compiler
pass, verifier, JIT, native set or run-time path is changed by ORGC.

[Results](results.csv) record 81 unchanged implementations and 81 matching
command checks. CLI help is compared after normalizing its new program name
and line wrapping. Four pre-existing missing-module refusals remain explicit:
the planner's cut-sensitivity, cut-site-influence and dynamic-key-audit reports
lack their old `plan` module, and the invalid-access report lacks `run`.
These are preserved failures, not successful command executions. Build-argument
recordings use fake compilers, and the guest-capture/image-ID shell bodies
also have exact source and syntax checks. No KVM run is claimed for this move.

The [complete frozen-name extract](whole-kernel/frozen.csv) records the real
saved final compiler stage. All 3,388 compiled members of the 3,707-name list,
all 1,997 current names and all 1,465 historical names produce byte-identical
ELF objects through the driver and the direct saved compiler, and match the
recorded objects. All statuses, stdout and stderr also match between paired
invocations. The union has 3,610 compiled members and 319 recorded earlier-stage
failures. Those failures were not recompiled; this is final-stage routing
equivalence, not fresh full-pipeline compilation, admission or binding proof.
The earlier checkpoint's missing cache bytes and both initial stopped checks
are described in the whole-kernel analysis; no bytes or outcomes are invented.

Real host builds cover the splitter, component linker and shared source/field
readers. The splitter build is byte-identical before and after dispatch.
Existing checks pass: planner preflight and provider metadata, five configured
source-tree tests, five retained-initcall controls, 37 effects image controls,
40 hint controls, eleven preparation tests and function-unit/closure linking
with 201 host differential inputs per form and BPF code generation. The
retained effects report reproduces its committed table exactly, including
100 recorded controls and ten unchanged outputs. Six driver/source-bundle
tests pass, including current archives and older or partly moved compiler
snapshots. No bounded host result is described as a kernel proof.

Source archives retain the new dispatcher and manifests. Explicit historical
source roots keep their original CLI where that area predates the driver;
the copied current study producer retains a separate host adapter catalog.
The catalog does not pretend its old compiler modules have new interfaces.
C++ compiler inputs stay with their original snapshots. The entry-tools patch
preserves WK's separate, uncommitted guest-package changes.

Raw host logs and diagnostics remain in `results/orgc-driver-20261027/`.
Reusable before sources and frozen names remain under
`/workspaces/ebpfos-orgc-inputs/`; scratch remains under `/var/tmp/ebpfos-orgc/`.
The Linux-primitives test was already incomplete in U's working edit; ORGC
updates only its old build invocation and does not execute or commit that
unfinished test body. Other workstreams' uncommitted files and staged entries are
preserved. One unpublished ORGC step is rebased onto newly arrived operator
commits with a three-way merge of the shared dirty documents; the raw rebase
receipt records the old/new commit IDs and the merged shared document paths.
