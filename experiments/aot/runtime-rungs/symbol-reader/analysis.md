# Cold BPF symbol enumeration

Question: can the existing kernel symbol reader retain its sequential position while complete-image programs remain loaded, without changing symbol visibility, adding dispatch instructions or retaining freed symbol nodes?

The complete Native49 runtime attempt repeatedly sampled in `bpf_get_kallsym`; each requested ordinal restarted at the list head. The shared all-body export finished separately. This repair addresses that observed cold lookup cost, not a compiler or verifier rejection.

The existing reader now caches its last node and ordinal under the existing writer lock. Forward reads resume there; backward reads restart normally. Removal invalidates the cache before unlinking. A failed try-lock uses the original RCU traversal, including when a debugger interrupts a writer. This changes symbol enumeration only. Program entries, ordinary calls and compiler output gain no instructions or padding.

## Setup

The focused native kernel is Linux 7.1.8+, build #8, compiled with Ubuntu Clang/LLD 18.1.3 from kernel base `ba2b57cb0798747280bc38d3e36f8e8dee6642a2` plus the reader repair. It uses the retained minimal Native49 configuration, BPF JIT enabled, and the existing KVM guest runner with a 2 GiB guest. The shared linker-script draft was present during the build and is retained separately; it is not part of this repair's commit. Exact image/config/exporter hashes, actual guest version and both kernel diffs are in `results/link-rung1-symbol-reader/inputs.json` and the adjacent patches.

The existing weak-definition host test also compiles the actual reader/removal bodies with address and undefined-behavior sanitizers. It checks forward/backward/repeated seeks, a busy writer, removal of earlier and cached nodes, appends and the empty/disabled namespace. The existing empty-export KVM test loads real syscall BPF programs through libbpf, reads their JIT symbols repeatedly while live and after closing their owners, then runs the unchanged production empty export. The diagnostic BPF input uses stock Clang; it makes no Native-ABI execution claim.

## Results

| Check | Result | Evidence |
|---|---|---|
| Native kernel build | Pass | `results/link-rung1-symbol-reader/build-status.json` |
| Sanitized actual reader/removal host control | Pass | `results/link-rung1-runtime/symbol-reader-unit-retry.log` and `.rc` |
| Live JIT symbol read/load/close and production empty export in KVM | Pass | `results/link-rung1-symbol-reader/kvm-syscall-status.json`, `kvm/empty-export/` |
| Complete Native49 runtime attempt preceding repair | Intentionally stopped; entry replacement and rollback unresolved | `results/link-rung1-native49-runtime/run-status.json` (143), `interrupted.json`, preserved serial |

The first host build lacked Clang sanitizer runtimes; GCC's sanitizers passed. Initial KVM setup attempts retained their failures: an incomplete host environment prevented libbpf compilation, the minimal kernel lacked the assumed network sysctl, and its disabled networking did not register the socket-filter program type. The final check uses the existing syscall program type and normal inherited environment. These are diagnostic setup failures, not a new failure of a compiled kernel body.

## Limits and conclusion

The focused check establishes safe cold enumeration for its exercised paths and the host control catches repeated head traversal. It does not measure a full-image speedup, prove concurrent-reader performance, or establish complete runtime publication, workload equality or restoration. Owner close can retire JIT code asynchronously; the guest checks safe reads after closing rather than immediate disappearance. Busy-writer fallback and exact cache invalidation are exercised by the host control.

The generic cold-reader repair passes its focused host and real KVM checks. Rung 1 live entry replacement and rollback remain open; subsequent full-runtime work must use a matching compiled/prepared/kernel input set. No second Source pipeline or coverage measurement was run.

## Temporary LINK continuation, 2026-11-03

The operator assigned the NUMS agent temporary LINK ownership because the cluster LINK and COMPILER workstreams cannot receive work before their quota reset. The existing generic reader repair is already committed in kernel34d129c5d; it is reused rather than duplicated. A fresh focused KVM run on the retained repaired build9 passes live JIT symbol reads, repeated reads after close, and the production empty exporter (13.814715472981334 seconds). The existing sanitized actual-reader/removal host control also passes (8.275775792077184 seconds). New exact commands, logs and terminal receipts are under `results/link-nums-runtime-repair/cursor/`.

The mutable `symbol-reader-native` directory was advanced from the historical focused build8 to the subsequent complete native/IR capture build9; the new guest version receipt confirms build9. The old build8 evidence above remains historical. Native49 predates this repair. Native49/AOT51 remain the historical canonical measurement; these repaired-build controls are not relabeled as those binaries and do not yet prove full runtime publication. The next step is the generic weak-symbol export repair, then a matching repaired runtime/AOT input set and actual measurement. The same agent is now repairing the mechanisms and will perform the requested measurement; no independent implementation-versus-measurement separation is claimed.
