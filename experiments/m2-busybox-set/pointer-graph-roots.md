# Pointer graphs across compiled calls on the BusyBox set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

On the matching 993-function BusyBox set, the generic graph binding keeps
BPF compilation at **220** and raises stock-verifier admissions from
**63 to 64 (+0 compiled / +1 admitted)**. `can_vma_merge_left` is the new
admission. The paired arms have identical compiled IDs; no control or prior
reference admission is lost. These are synthetic-entry admissions, not
compiled BusyBox substitution; `D_L` is
unchanged.

| Same-IR arm | BPF compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing shallow binding | 220 | 63 |
| Source-derived pointer graph | 220 | 64 |
| This rule | 0 | +1 |

The preceding set's largest verifier first-failure class was invalid access
(52 functions); missing external BTF (65) is separate import work. Some
invalid stack reads are classified as pointer-type failures. The shallow
caller cannot initialize fields accessed by a compiled callee, or fields
inside a child object. The new rule derives those layouts from the LLVM
call graph and pointer loads, without function-name cases.

Whole-kernel `--entry-pointer-graph` implies `--entry-pointer-fields`.
The pass follows constant-offset loads and pointer arguments to defined
direct callees, including interior pointers. Repeated loads of one field
share a child. Objects containing pointer fields use aligned caller stack
storage; scalar-only leaves keep the checked map storage. Every stack
object receives unknown scalar map contents before its child pointers are
stored. The callee bodies, loads and scalar-dependent branches are unchanged.
No typed pointer is stored into a map value, and the stock verifier checks
the emitted program normally.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/s-busybox-pointer-graph-20261003/`, `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-pointer-graph-context-20261003/`, `results/s-busybox-pointer-graph-context-20261003/paired-shared.py`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#pointer-graph-roots).
