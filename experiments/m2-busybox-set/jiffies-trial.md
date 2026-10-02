# Native `jiffies` read lowering trial

On the clean pinned `08c459978` x86-64 image, two traced functions first
failed libbpf loading because the native `jiffies` global has no external BTF
record. The kernel source aliases `jiffies` to `jiffies_64` on x86-64, and its
standard `bpf_jiffies64` helper returns `get_jiffies_64()`. An isolated LLVM
pass changed only 64-bit loads from the external `jiffies` declaration to
normal BPF helper calls (ID 118). It changed one load in each function and
left two admitted controls untouched.

Both arms used the same linked IR, pinned F/P/U/arena pass revision
`d9d9aace1c202d0658e1e014aeefa3e434b937c0`, round-16 KOperation table,
and matching four-vCPU KVM image. The baseline and trial each emitted four
BPF objects and submitted all four to the stock guest loader.

| Function | Baseline first failure | Trial first failure |
| --- | --- | --- |
| `calc_global_load` | missing external BTF for `jiffies` | verifier pointer type: native `.bss` map reference was not created |
| `calc_global_load_tick` | missing external BTF for `jiffies` | verifier invalid access |
| `task_work_match` | admitted | admitted |
| `__file_ref_put` | admitted | admitted |

The trial reached ordinary verifier checks for both affected functions, but
**added no admission**. Five functions are in these two roots' same-IR
direct-caller closure; the traced callers have separate unmapped x86
operation stops. Because compiled and verified coverage did not rise, the
experimental pass and driver option were removed. The retained raw trial
source and logs allow this effect kind to be revisited after the native-state
boundary is handled. This is a verifier-load comparison, not live component
execution. Arena compat isolation is not verification.

Raw split, compiler, BPF objects and KVM logs for both arms:
`results/m2-jiffies-trial-20261002/`.
