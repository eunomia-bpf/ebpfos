# Logged write endpoints, 2026-10-06

The assigned 109 "terminal instruction" failures are **39 atomic and 70
store endpoints**. These are the last instructions printed during verifier
analysis, not the last instructions of the programs. The completed guest
log contains **zero `last insn is not an exit` diagnostics**. All 109 cases
return `-EACCES` after reaching instruction analysis; this is not evidence
of missing exits or incorrect `noreturn` lowering.

The generic L1 `ebpfos_btf_struct_access()` callback in
`kernel/kernel/bpf/syscall.c` rejects writes without logging a reason when
the pointer is readonly/untrusted/nullable or the component lacks a matching
field declaration. The stock loader supplies the component flag but no field
declarations. Examples include `___free_pages` (page refcount atomic),
`_raw_spin_trylock` (spinlock compare-exchange), `_raw_spin_unlock` (byte
store), and `chacha_permute` (store through an untrusted typed pointer).
The logs do not distinguish each callback denial branch. Writable authority
and pointer provenance must be established; an IR exit cannot supply them.

The reporting code now separates `atomic_at_verifier_log_end` and
`store_at_verifier_log_end`, retaining uncertainty about the exact denial
and preserving genuine control-flow diagnostics. No compiler IR, kernel
rule, verifier budget, object, or load verdict changes.

## Evidence and counts

Replayed the complete real-KVM evidence from
`results/m2-repin-6531-20261006.tar.gz` with the old and new reporter.
Every stage, emission flag, raw diagnostic and pending state is identical.
The source992 control has 111 endpoints: 39 atomics /72 stores. The current
1,006-root projection retains 979 source roots and excludes two store cases.
It still has 27 missing builds and is not a matching-source rebuild.

| Scope | Compiled | Admitted | Moved past load |
| --- | ---: | ---: | ---: |
| Retained source992 objects on 6531 | 768 | 22 | 0 |
| Current1,006 projection | 758 | 22 | 0 |

Latest completed R composition remains **768 compiled /22 admitted and
bound /20 clean running**, 1,871 compiled calls, zero counted fallbacks and
identical BusyBox output: `results/r-unified-c850-reuse-20261006.tar.gz`.
This reporting correction changes compiled/admitted/running by **0/0/0**.
No fresh KVM execution is claimed; the matching 6531 rebuild is pending.

All 58 reporting regression tests pass, including the observed atomic/store
endpoints and a distinct explicit missing-exit diagnostic. Raw per-function
cases, endpoint tables, paired replay summary and test output:
`results/p-terminal-20261006.tar.gz`. No large IR or image is archived.
