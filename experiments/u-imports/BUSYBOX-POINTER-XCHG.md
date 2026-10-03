# Matching-image BusyBox pointer exchange, 2026-10-03

The generic U machine pass now lowers the exact x86 `xchgq ${0:q}, $1`
pointer form to LLVM `atomicrmw xchg` with sequential consistency when it can
prove the memory address is eight-byte aligned. A known alignment or a
dominating eight-byte-aligned load of that address supplies the proof. The
form table recognizes this machine import; the pass leaves sites without
alignment proof untouched. On an extracted `free_one_page`, `opt-18
-verify-each` emitted `atomicrmw xchg ptr %23, ptr null seq_cst, align 8`.
The BPF backend emits a native 64-bit exchange for aligned atomic IR;
unaligned atomic IR requires an unresolved compiler runtime call, which is
why this rule requires alignment proof.

Paired full-set runs used the same selected 993 BusyBox-executed functions,
Clang/LLVM 18.1.3, source IR, and matching image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Each arm completed three batches in a real four-vCPU KVM guest, with an
`F_GUEST_END` marker in each guest log. The baseline froze committed U code;
the candidate differs only by this pointer-exchange rule.

| Arm | BPF compiled | Stock verifier admitted | Pipe-write slice compiled/admitted |
| --- | ---: | ---: | ---: |
| Baseline | 239/993 | 61/993 | 4/16, 1/16 |
| Candidate | 241/993 | 61/993 | 4/16, 1/16 |

`_raw_read_lock` and `uprobe_munmap` gained BPF objects; both fail guest load
on unresolved external BTF imports. There is no new verifier admission. Their
final assembly does not contain a pointer exchange, so the measured object
gain is from allowing this recognized form through preflight and subsequent
optimization, not evidence that an exchange-bearing object loaded. The
alignment-guarded lowering is confirmed separately on `free_one_page`.
The pipe-write call path has no gain from this rule.

Raw coverage, preflight records, compiler failures, and all six KVM guest
logs: `results/u-busybox-ptr-xchg-20261003/{baseline-full,candidate-full}/`.
These are synthetic-entry tests, not live component replacement. Arena
compatibility provides isolation, not verifier admission.
