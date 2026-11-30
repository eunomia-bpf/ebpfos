# Clear accessed and dirty bits can hide later page use

**Question.** After clearing a warm translation's hardware accessed (A)
and dirty (D) bits, do subsequent operations set them again? Does INVLPG
change the observation even when the data bytes never change?

**Setup.** One native module owns an allocated page and a private writable
4-KiB vmap alias. Only a worker bound before wakeup to CPU 1 and its pinned
hard-timer callback access that alias. Each case resets its leaf PTE,
invalidates locally, then warms the translation with a same-value byte
store. The PTE is sampled, A/D are cleared without changing any other bit,
and MFENCE orders the PTE write. Mode 0 keeps the cached translation;
mode 1 executes INVLPG before the measured instruction. Six forms are NOP,
byte load, same-value byte store, CLFLUSH, PREFETCHT0 and PREFETCHNTA.
There are 16 trials per form/mode in task and hard-timer contexts:
384 cases / 192 actual callbacks.

The preparation/operation/sample window masks local IRQs in both contexts.
Each post-operation PTE is captured after MFENCE and **before** cleanup
or data inspection. Inspection uses the retained direct alias, not the tested
translation. Cleanup restores the original PTE and invalidates locally;
each timer and the worker are joined before state reuse or module removal.
Only ordinary load/store A/D outcomes after INVLPG are assertions; other
bit outcomes are observations. MFENCE does not give a prefetch hint a
guaranteed completion rule.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. QEMU 8.2.2 uses
real KVM, `-cpu host`, four vCPUs and 512 MiB, reading the existing image
in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest vendor is
AuthenticAMD, AMD EPYC 7R12. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran.

**Result.** Every warm sample has A=D=1; every cleared sample has A=D=0.
Each table cell summarizes 32 trials, 16 per context:

| Operation after clear | A/D without INVLPG | A/D with INVLPG |
|---|---|---|
| NOP | 0 / 0 | 0 / 0 |
| Byte load | 0 / 0 | 1 / 0 |
| Same-value byte store | 0 / 0 | 1 / 1 |
| CLFLUSH | 0 / 0 | 1 / 0 |
| PREFETCHT0 | 0 / 0 | 1 / 0 |
| PREFETCHNTA | 0 / 0 | 1 / 0 |

All 192 non-invalidated samples keep both bits clear, including 32 loads
and 32 stores. INVLPG precedes 160 A-set samples and 32 D-set samples.
All page bytes remain `0xa5`, including after the store: unchanged bytes
do not imply that no write occurred. The 64 byte loads change only RAX's
low byte to `0xa5`; full results, all page words and unrelated PTE bits
independently match. The recorded mask is 96, hardware bits 5 and 6;
Linux's separate software dirty bits are not the measurement.

All guards, contexts and timeouts pass. Task entries have preempt count 1
and IRQs enabled, while the inner window masks IRQs. Hard entries have
hardirq mask 65,536, preempt counts 65,537/65,538/65,795 and IRQs disabled.
Page-fault disable count remains zero; every call restores its entry state.
All 1,154 semantic records match the CSV. No final-build warning, guest
BUG/WARNING, watchdog notice or extraction error occurs.

Load windows have median 70 ns without INVLPG and 130 ns with it in both
contexts; stores have 70/140 ns. CLFLUSH medians are 370/425 ns in task
context and 380/440 ns in hard context (without/with INVLPG). All measured
windows span 60–550 ns. Timer waits have median 528,765 ns and maximum
561,080 ns, including the requested 500,000 ns delay. Windows include
clocks, MFENCE and the PTE read, with warmup and INVLPG outside the window;
they are not isolated instruction cycles or native/BPF overhead.

The first host build failed on a `%llu` log of `pteval_t`, which is
`unsigned long` in these frozen x86-64 headers. Casting the printed value
to the format's type produced the final build. The original source and
diagnostic remain retained; the first attempt never reached KVM.

**What it teaches.** Clearing a PTE's A/D bits does not reset a cached
translation's knowledge of them. Preserving the source's invalidation and
access order matters to page-use observations. The
[primary paging reference, optional invalidation](https://cdrdv2-public.intel.com/812386/253668-sdm-vol-3a.pdf#page=159)
warns that clear bits after omitted invalidation cannot establish absence
of later accesses or writes. Cache operations can also change hardware-owned
page-table state without changing data bytes. Prefetch A-bit results are
bounded samples, not a guarantee of cache placement or hint completion.
This tests one private alias on one CPU; it establishes no remote shootdown,
concurrent page-table mutation, user mapping, EPT, NMI, reclamation or
compiled replacement behavior.

**Evidence.** This README analyzes
`results/px3-pte-access-dirty-rearm-20261010-01/` (host failure, six compressed
files, including original source) and
`results/px3-pte-access-dirty-rearm-20261010-02/` (final KVM run, 12 compressed
files including complete logs, disassembly and independent audit).
Adjacent [measurements CSV](measurements.csv): 390 rows / 93,472 bytes,
two diagnostic rows and 388 final rows. Raw checksums pass and raw remains
retained. Lessons: [A/D rearming](../../../../../archive/lessons/cleared-pte-bits-do-not-reset-cached-translation.md)
and [PTE printing type](../../../../../archive/lessons/pte-value-print-format-type.md).
No canonical IR, BTF or image was copied or changed; no whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/pte-access-dirty-rearm/run.py --out results/px3-pte-access-dirty-rearm-<new-run>
python3 experiments/proto/archive/native-abi/pte-access-dirty-rearm/analyze.py --out results/px3-pte-access-dirty-rearm-<new-run>
```
