# Measured page-order prefix and retry

`results/proto-page-zone-20261014-preflight/` contains the focused canonical extraction and actual layout receipt. Its first host session became unavailable without a focused IR or completion receipt; the compressed incomplete-attempt record assigns no cause and claims no execution. The retry completed. Only this function was selected; canonical IR, BTF and images were not copied.

`results/proto-page-zone-20261014-01/` contains frozen C++/reader/controller sources, generic cut, existing lowering plugins, focused source, generated IR/objects, build receipts, machine disassembly and separate native/BPF KVM outputs, all compressed. LLVM is 18.1.3; QEMU is 8.2.2. Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63 SMP PREEMPT_DYNAMIC, built with GCC 13.3.0 and GNU ld 2.42. The reused diagnostic Linux image SHA256 is `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, from `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`; this is distinct from WK's recorded `533673dfcfd0` image. Frozen transport receipts show `-enable-kvm -cpu host -smp 4 -m 1024`; both guest controller receipts return zero. Native and BPF run separately.

| Form | Admission | Processed instructions | Record | Compared calls |
|---|---|---:|---:|---:|
| Uncut control | Infinite-loop rejection at instruction 56 | 128 | 48 bytes | 0 |
| One step | Admitted | 739 | 112 bytes | 648 |
| 16-step group | Admitted | 822 | 112 bytes | 648 |

The work limit remains 1,000,000 in all logs. Step/group objects contain 478/541 translated instruction slots and 2,474/2,759 JIT bytes. Their independently checked global step uses one cut and eight spills; no source loop remains. The 17,440-byte diagnostic map includes observation storage and a generously allocated frame, not just the 112-byte continuation. Existing MC lowering reports two changed instructions, zero unmapped, with the original aligned pointer exchanges; no native declaration or KOperation is added.

The original native body and its observed clone agree on all 648 cases. Ptrace checks the correctly zero-extended 64-bit private order and successor link before all 6,912 original atomic attempts. Across both BPF forms, all 1,296 one-time order stores, 1,296 volatile head reads, 16,416 total source writes, 13,824 atomics and 12,528 staged external writes match the reconstructed native sequence. Single-step pending returns equal the 5,724 original back edges; grouped pending returns total 216. Trace, byte-prefix, final-memory, result, access, done-reentry, invalid-phase and sentinel error counts are zero.

The distinct observation is the initialization prefix: 432 original calls cross a cut, including 144 with bit 31 set in the unsigned order. Their compiled comparisons retain exactly one order store, before every publication attempt, and preserve neighboring bytes. Resuming at the entry would replay this completed store. See the README for the precise cut, 14 saved words and resume sequence; CSVs preserve per-case results, every atomic attempt, coverage and raw locations. The report recomputes every event rather than trusting aggregate verdicts.

WK selection is `loop_bound`, 841 overlapping BusyBox closures, zero original admission gain. The successful private-memory experiment answers the entry-prefix/cut question; it does not prove completion under unlimited interference or supply live typed-page/head ownership, lifetime, SMP or runtime continuation. Those remain compiler/runtime obligations for U and subsequent WK measurement. The already measured generic list retry is referenced, not counted as a new question.
