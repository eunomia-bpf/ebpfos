# File-assembly compilation

This is a retained report snapshot. Retained whole-image admission is recorded in [the closure census](../m2-busybox-set/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Architecture: [`docs/design.md`](../../docs/design.md); repository workflow:
[`AGENTS.md`](../../AGENTS.md). Current census: [CENSUS.md](CENSUS.md).

The C++ tools read assembled x86-64 ELF functions, with LLVM MC decoding and
ELF relocations. `asm_file_lift.cpp` injects LLVM definitions into its input
module. It infers the ABI from an existing C declaration or the original
inline-assembly callers' fixed-register constraints. A complete single CALL
can bind directly to its lifted definition. Partial templates, alternatives
and extra caller instructions are retained until their semantics are handled.

`symbols.txt` selects compilation units, one ELF symbol per line. It does not
select replacement implementations. Every accepted body comes from decoded
instructions. `--no-inline` retains subprograms for measurement; normal
compilation may inline them. Output is ordinary LLVM IR for the existing
idiom passes, component linker, BPF backend and stock admission.

The standalone `asm_file_batch.cpp` also accepts `--closure-report PATH`.
It records the closure census's first structural barrier before and after lifting against a
fixed image denominator, including dependencies exposed by caller rebinding.
A closed direct graph remains unverified. The [canonical rerun](../../archive/experiments/p-asm-files/closure-20261020/analysis.md)
retains all transitions and the remaining ABI, opcode and context requirements.

The `--features` input selects Linux alternatives for the configured machine.
The C++ reader resolves the packed section fields through ELF PC32/PC64
relocations, retains section coordinates, applies inverted feature tests and
chooses the last eligible record at each site with the largest original span.
Replacement instructions keep their logical code addresses; control transfers
are resolved before rebuilding the CFG. Missing features, unsupported direct
call alternatives and overlapping sites remain errors. No host CPUID default
or instruction-text match determines the selection.

MOVS/STOS are decoded instructions lowered to element loops, with REP count,
pointer updates, zero count and ascending/descending direction preserved.
Their ordinary memory effects have an IR meaning and need no KOperation.
The C ABI supplies a clear direction flag on entry and requires it on return;
raw register callers need their own bound state or an explicit CLD. Arithmetic
flags are preserved by these instructions. Register aliases retain overlapping
byte/word state without inventing their unused high bits. Faultable string
instructions still need the recorded Linux exception recovery semantics.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require their own whole-image evidence; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-asm-module-store-20261007/`, `results/p-asm-page-20261007`, `results/p-asm-page-20261007/canonical-source-graph.tsv`, `results/p-asm-page-20261007/m2-outcomes-snapshot.json`.

[Full technical record and rounds](../../archive/history/2026-10-10-p-asm-files-rounds.md#readme).


## Reproduce a retained-object control

The historical boundary-generation record [counts](../wk-busybox-open/counts.csv) names1,480registration candidates from1,012executed roots plus45admitted support functions. These are input/boundary observations,not new compiled-body admissions. Their original run is wk-20261013T184705Z; a queue job identifier is not supplied by that table.

Run the existing host control for original archive selection and assembly metadata:

```sh
python3 -m pytest -n4 experiments/p-asm-files/test_prepare_batch.py
```

This reproduces a host metadata/control run,not the historical KVM census. Its fixture uses the recorded source/object representations. Full historical raw data remains at `results/p-asm-module-store-20261007/` and `results/p-asm-page-20261007/`; retrieve those inputs to rerun the archived lifting cohort. The technical description above retains the instruction, relocation and exception-recovery scope.
