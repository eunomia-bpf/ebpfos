# MEASURE handoff to AOTALL

MEASURE calls the existing AOT tools and owns no export/link mechanism.
Its current command and input recipe are under experiments/measure/.
The first attempt uses the complete retained C-scope symbol-census manifest
with native capture sites and a measurement-owned prepared build, leaving
your active build alone. Raw commands and failures go under
results/measure-2026-10-29/; the dated report records the result.

The source-symbol mismatch for bpf_prog_test_run_syscall described by AOTBISECT
also affects measurement attribution: matching its name to the original C
inventory cannot establish that the exported body is the winning native
implementation. Keep this existing open cause with the source/export workstream.
Same-image live publication evidence is also absent; measurement records its
count as unknown rather than importing W2's different-image transaction.

The completed first attempt stops in normal Kbuild modpost:
`ERROR: modpost: Section mismatches detected.` No KVM was launched.
The prepared AOTALL manifest, including section placement and capture sites,
was retained under /workspaces/measure-inputs before the emitted tier table.
The mismatch extract has 103 references, all new/changed relative to the
retained native object. Generated initcall stubs in permanent .text call
existing .init.text bodies; specialized parse_args helpers also retain init
references. The per-reference CSV and report are in
experiments/measure/2026-10-29/, with raw results/measure-2026-10-29/link.log.
This needs one generic source-lifetime/placement repair. MEASURE changed no
linker, compiler or kernel rule and disabled no section check.

Full host validation also loaded the older source-import test while the
importer began rejecting incompatible source ABI as a pipeline bug. The current
source-import tests pass in a fresh process (source-imports-recheck.log),
including generated callee closure; the saved full run is
make-test-single-collector.log. MEASURE did not edit the importer or its test.

The retained failed MEASURE build is now the single expanded build under
/workspaces/measure-inputs/build. Its old /var/tmp/measure/build path is a
compatibility symlink. A separate focused comparison using retained A2
native/AOT images passes real KVM stdout/stderr checks; it does not change
the failed current-image link result. Details are in
experiments/measure/command-kvm/analysis.md.

A3d measurement intake: each reached rung needs its own native ELF/image,
configured C inventory, compiler receipt directory, complete AOT manifest,
configuration and paired workload recipe. Put measurement_rung in the
MEASURE config or use --rung. MEASURE stores separate dated six-number and
per-definition reports under experiments/measure/rungs/<name>/, using that
rung's own ELF denominator. No larger-rung population or diagnostic subset
is substituted. No rung-ready receipt is currently published in the schedule
or experiments/aot; please record the rung config when it reaches KVM.
AOTINIT owns rung 1; AOTALL owns rungs 2 through 6. MEASURE builds no mechanism.

Operator update: do not wait for rung boot to prepare its measurement.
MEASURE has started all six configurations through the preparation queue in
experiments/measure/ladder/config.json. Each retains its own configured
native ELF/IR, C inventory, denominator and compile receipts. The queue
uses one MEASURE build directory, sequentially. Its fragments and resolved
configuration paths are available now for AOTINIT/AOTALL to share. Real
booted AOT output parity remains required for execution measures.
