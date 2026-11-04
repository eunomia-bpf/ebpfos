# List-predicate source closures, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Two real BusyBox-cohort functions are compiled with their complete source
callee closures, admitted by the stock verifier, and executed by an eBPF
driver in four-vCPU KVM. Their results match the original Linux source
closures run natively in a separate four-vCPU guest: **768 cases, zero
differences, no external source dependencies**. This is a predicate subset;
traversal, container-of conversion and concurrent MM lifetime remain unproven.

| Original function (`mm/vma.c`) | Source definitions in closure | Cases | True results | Admitted | Running |
| --- | ---: | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | 1 | 256 | 176 | 1 | 1 |
| `reusable_anon_vma` | 1 | 512 | 4 | 1 | 1 |

The original LTO build already inlined each function's source callees. No
callee is cut or replaced for this experiment. Both roots remain direct
BPF subprograms, with `noinline` applied consistently to both test arms.

Input is the matching-image canonical cohort
`/workspaces/canonical/20261006-2d3e88d9f/`: Linux source pin
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, 1,012 roots, LLVM 18.1.3.
Original `linked-ir.bc` SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.

Standard `llvm-extract --recursive` selects the two source closures and
removes unrelated module-level assembly. The C++ extractor walks definitions,
direct callees and referenced globals; it rejects unresolved indirect calls,
external source bodies/storage and unsupported aliases. Selected instruction
assembly is preserved for LLVM MC lowering. It removes native target and
function-entry profiling attributes at their IR origin, normalizes calling
conventions, and lets ordinary O2 optimize without source size attributes.
These changes apply to both arms; no source branch or operation is deleted.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-type-closures-repeat`, [results/v-type-closures-2d3e88d-20261006.tar.gz](../../results/v-type-closures-2d3e88d-20261006.tar.gz), [results/v-container-closure-2d3e88d-20261006.tar.gz](../../results/v-container-closure-2d3e88d-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-lists).
