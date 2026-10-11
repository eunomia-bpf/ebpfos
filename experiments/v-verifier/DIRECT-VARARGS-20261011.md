# Direct calls to escaped variadic functions

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve escaped callback interfaces; clone real bodies for eligible direct calls, then use the existing SysV varargs ABI. | WK next containing full run pending. Core `do_check` now compiles through all normal stages and assembly checks; matched baseline fails at `verbose`. No Linux admission claimed. | 8,192 separate native/eBPF KVM pairs, zero differences across six words, 8,000 distinct returns. One global independently verifies; source-static helper checked in caller context; 619 instructions processed. |

[Key CSV](DIRECT-VARARGS-20261011.csv), [paired cases](DIRECT-VARARGS-20261011.cases.csv).
Raw: `results/v-varargs-calls-20261011/`, compressed as
`results/v-varargs-calls-20261011.tar.gz`. Only the touched core caller was
compiled; WK remains the sole full run. Its `052645Z` table retains all four
prior V repairs; the new `081925Z` compiler checkpoint still rejects `do_check`
at `verbose` and has no admission delta yet. Nine eligibility profiles and the separate caller/body link pass; both direct and escaped
callback host paths match in 1,032 pairs each. Original addresses, prototypes,
source effects, unsupported calls and binding sites remain.

The first scoped extraction omitted the real by-value callee's debug types;
retaining that body restores the existing copy lowering. The first KVM control
externalized the static helper and rejected its pointer-chain read before
execution. Restoring source linkage completes the control without a new
pointer contract. An initial final-emission check omitted `EBPFOS_TYPE_BTF`
and failed before execution; the corrected check emits the exact guest object.
These attempts remain raw. LLVM 18.1.3/BPF v3, four-vCPU separate guests;
image hashes and unchanged verifier limit are recorded. This tests the generic
direct path, not the Linux verifier body or a globally admitted varargs helper.
