# U: exact subword locked bit updates

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC-decoded LOCK AND/OR, byte/halfword; ordinary typed destinations and source field authority | **WK pending.** Three canonical bodies now compile: `uprobe_munmap`, `shmem_lock`, `free_to_partial_list`. Latest WK screens 77 LOCK OR8 failures; neither that count nor compilation is admission. | **1,024/1,024** instruction-family source records match separate native Linux/BPF KVM guests, four CPUs; all 64 bytes and return values. |
| Match local/locked proof scratch to actual machine state | Both stack-only counterexamples return **0**, previously **777** despite a different proof value. No whole-image gain claimed. | Same differential remains exact after repair; source global independently admits, 91 processed instructions. |

Kernel **545b245f4** is pushed before the parent gitlink. Each descriptor emits
one exact-width LOCK memory instruction followed by register-only MOVs clearing
proof scratch/return; no XOR overwrites source flags. Stock memory checking
sees the actual load, computed scalar, store and writer authority. Pointer
partial stores, missing/another-global authority, invalid destinations/bounds,
read-only scalar CPU slots and malformed payloads reject. No verifier or budget
change, memory representation, inserted source guard or annotation (**0**).

Raw: `results/u-locked-bits-20261011/`, compressed. Final `r3-state/` matrix:
**10 valid admissions, 2 privileged stock diagnostic admissions, 8 refusals**;
typed kernel-object cases are load-only. Both scratch executions use initialized
private stack memory. The first uninitialized-read expectation was wrong:
CAP_PERFMON stock reads also admit; neither indeterminate read was executed.
Before repair both the existing local OR and new LOCK OR exposed inconsistent
r3 state. Both now clear r3 in proof and native code; all 20 controls pass.
One earlier attempt lacked sysfs/BTF. Selected standalone canonical loads fail
libbpf resolution of real callees; no substitutes or body verdicts. WK retains
the complete closure obligation. Sequential valid effects and decoded LOCK
instructions do not constitute a concurrency or lifetime proof.

[Every verifier message](locked-bits-20261011-verdicts.csv),
[all differential records](locked-bits-20261011-differential.csv),
[canonical compilation](locked-bits-20261011-compilation.csv),
[failed attempts](locked-bits-20261011-attempts.csv),
[actual artifact identities](locked-bits-20261011-identities.csv),
[19 host checks plus 536 existing checks](locked-bits-20261011-host.csv).
