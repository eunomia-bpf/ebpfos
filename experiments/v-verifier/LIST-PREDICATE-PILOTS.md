# Native-list predicates and one bitfield reader, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Two real current-cohort functions now pass the native-list **predicate**
subset: `is_mergeable_anon_vma` and `reusable_anon_vma`. Their complete
original bodies are compiled by existing C++ LLVM passes, stock admitted,
bound and called in place. This is a bounded read/predicate demonstration;
list traversal, container conversion and writable links remain unproven.
One bitfield reader, `tracefs_d_revalidate`, also runs, below the required
paired pilot threshold. No broad rollout or whole-cohort gain is claimed.

| Function | Idiom | Fresh stock admitted | Default BusyBox compiled calls | Focused compiled calls | Fallbacks |
| --- | --- | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | Native-list singularity predicate | 1 | 5 | 425 | 0 |
| `reusable_anon_vma` | Native-list singularity predicate; READ_ONCE pointer result | 1 | 14 | 250 | 0 |
| `tracefs_d_revalidate` | `eventfs_inode::is_freed` bitfield read | 1 | 0 | 3,552 | 0 |

The default pipe-and-cat BusyBox workload runs **2/3**, **19 compiled calls**.
The focused workload runs **3/3**, **4,227 compiled calls**, zero fallbacks.
Both have native-equal stdout, workload exit zero and first divergence **−1**.
Each guest uses **four vCPUs / 3 GiB**, reaches `F_GUEST_END`, exits QEMU zero
and has empty console recovery. The separate fresh stock-load guest admits
all three objects. First load-rejection classes **(a)/(b)/(c) = 0/0/0**.

The focused workload retains pipe-and-cat, runs a userspace
[VMA split/merge/fork/fault program](list_predicate_workload.c) for 64 rounds,
and performs 32 tracefs event-directory lookup rounds through
[BusyBox](list-predicate-workload.sh). The same executable and shell script
run before and after binding. The demonstration covers those source-valid
states; it is not exhaustive testing of list shapes, concurrent destruction,
bitfield values or native memory state. Counters cover the workload interval
and its control boundaries, not a call-share denominator.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-list-predicates-2d3e88d-20261006.tar.gz](../../results/v-list-predicates-2d3e88d-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#list-predicate-pilots).
