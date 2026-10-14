# Typed field inputs — 2026-10-14

| Rule / WK cause group | Size | Newly admitted | Differential |
|---|---:|---|---|
| Stock BTF trusted-field paths, with every loaded pointer NULL-checked | 118 | **1: truncate_setsize**; paired own bodies/full loads 5→6, no losses | 4,096 VMA→file→inode reads match native stat in L1; separate native guest completes 4,096 oracle records |

The complete largest V typed-entry group comes from WK's completed
`163005Z` table. All 118 cached compiled units are checked in one paired KVM
scope (236 loads), using unchanged image `1a673131a445`, checker `215e4ffe8`,
four CPUs/4,096 MiB and unchanged budgets. Twelve entry objects change;
`llvm-diff` preserves every original body in both arms. The producer discovers
paths from the image's stock trusted-field schemas and requires the source
pointee's complete matching layout. It adds no pointer casts or verifier rule.
Seven host path checks pass. Rebuilding against the current committed headers
preserves all 118 tested candidate ELF hashes. WK's next containing-run gain
remains **pending**.

The differential reads the executing process's real mapped file. Each guest
compares its own inode number; native inode 9 and L1 inode 10 are distinct
filesystem instances. Modes agree. Callback counters prove 4,096 executions.
**truncate_setsize is load-only**: its mutation and original caller protocol
are not executed by this observer.

Older regressions remain: `find_task_by_pid_ns` rejects the namespace byte-map
entry; `mmap_action_prepare` cannot resolve `simple_ioremap_prepare`;
`prep_new_page` cannot resolve `do_no_restart_syscall`; WK still reports
`find_mergeable_anon_vma`'s scalar-only `ma_state` native ABI. A withdrawn
namespace producer plus two source-guarded, U-owned nullable output contracts
reaches instruction19, then rejects the opaque `__radix_tree_lookup` return as
`scalar_or_null`. Neither candidate is landed. Two earlier 102-root probes
also gain zero: the field probe requires an additional inode NULL guard because
the VMA callback retains legacy pointer types.

[Key CSV](TYPED-FIELD-INPUTS-20261014.csv) records every paired verdict, stop,
object/source hash, execution aggregate and image identity. Raw:
`results/v-typed-global-inputs-20261014/` (compressed records, KVM archives,
observer outputs and `checks.tar.gz`). No full-image batch or canonical copy.
