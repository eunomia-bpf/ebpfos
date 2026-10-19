# VMA merge predicates and the serial baud encoder

Eight KVM boots pass **264 complete workload windows** in both run orders,
retaining **7,717 samples** with zero observer recursion losses. Both VMA
predicates and the baud encoder execute and restore. All three obtain matching
input classes, although the VMA predicates match only in the reversed-order
repeat. Those missing first-order comparisons are not given prices.
[Function coverage](scale-functions.csv), [actual repeat costs](scale-function-repeats.csv).

The baud encoder has the largest new difference: native/compiled body medians
are **155→617.5 ns and 187.5→657.5 ns**, adding 462.5/470 ns (3.98×/3.51×).
Each repeat has twelve common classes covering four requested baud rates in
three windows. Its apparently smaller compiled root (93→58 instructions,
303→269 bytes) hides **128 bytes of saved loop state**, a generated callback
and the generated loop step. The full graph excluding the load-test stub is
**697 instructions/2,696 bytes**. The step alone has 615 instructions and 115
conditional branches; its IR includes three switches with 63 constant arms,
18 loads and 25 stores. These are static counts, not executed frequencies.
Loop-state traffic, dispatch and code expansion explain substantial additional
work; no individual timing charge per branch or state word is isolated.
[Root code](scale-code-counts.csv), [all generated bodies](baud-generated-bodies.csv),
[step structure](baud-step-structure.csv).

The left/right VMA predicates have thirteen/ten exact-word classes only in
repeat one, with native/compiled medians **40→90 and 30→50 ns**. The small
matched populations are 30/23 and 26/32 samples. Their roots grow 34→163 and
53→193 instructions, with 22/24 checked reads and 22/25 explicit NULL guards.
Neither root has saved loop state or native boundary calls. Matching the
kernel-stack argument words does not equate the pointed-to VMA trees or flags;
these spans do not isolate a universal compiler tax. Unmatched samples and
the complete first repeat remain visible. [All input joins](scale-matched-classes-00.csv).

The serial command requests 9,600, 19,200, 38,400 and 115,200 baud, reads both
speeds back after each change and restores the original speed/flags before
closing. All **768 requested transitions** pass across the main arms, plus
ordinary modem-status, pipe-limit, sysfs, BusyBox, file, pipe, process, memory
and other workload checks. The encoder is sampled at period one, avoiding
aliasing the four-rate cycle with the default period eight. Actual signature
tables record that override; VMA sampling stays at eight. Native Linux boots
separately, using the same monotonic clock and checked TSC clocksource.
Probe-free ratios are 1.142–1.155 for the serial command; ordinary jobs vary
widely and reverse rankings. These partial-kernel profiles do not price a
completed compiled OS. Body probes include observation work and exclude the
entry binding jump. [Workloads](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).

## Source and scope

Retaining the original local helper bodies removes the two VMA roots' earlier
unregistered-helper stop. Each complete load contains seven global functions
including its load-test entry. No native registration is added. The first
extractor lacks the requested call-closure option and stops before compilation;
rebuilding the committed extractor fixes that tool mismatch. The ordinary
closure compile then admits/prepares both roots in one admission KVM.
The source still contains its original checks and helper work.
[Every attempt](source-outcomes.csv).

Two newer committed witnesses compile from C: the baud encoder admits, while
shmem_create refuses its unregistered shmem_mknod call. Retaining that helper's
source exposes a later printf-style argument-packet/native-prototype mismatch;
that attempt stops before admission. Two other new verifier-state witnesses
compile but refuse a nullable write destination before bulk initialization.
Those functions receive no timing credit here. The subsequent bulk-initializer
compiler work is recorded separately.

The run freezes 276 names from WK's committed ledger. The current union is
**278 witnessed names**, joining two further entries from V's committed
[execution receipts](../../../../experiments/v-verifier/ENTRY-FIELD-LAYOUT-20261019/live/functions.csv),
with 64/384 actual hits. WK's edited aggregate rows provide only their IDs and
source names. The initial four-name selection stopped because those two rows
were absent from the committed aggregate; this does not negate the independent
committed execution evidence. Current coverage becomes **211/278 body prices,
216 sampled and 222 active**. Two further names have suspended wall spans;
67 body prices remain missing. Main comparisons/diagnostics total **156 KVM
boots/2,988 passing windows**; admissions, pilots and failures are separate.

The first four-boot pilot passes 44 windows/1,234 samples with two common VMA
predicates; the baud function is active but uncalled. Adding actual serial
speed operations gives another four passing boots/44 windows/1,208 samples:
the baud encoder matches, while VMA address words do not. Main runs retain
all data rather than taking a faster pilot. [First pilot](pilot-summary.csv),
[serial pilot](serial-pilot-summary.csv).

Raw: `results/u-overhead-vma-merge-20261019/{source,closure-current,pilot,serial-pilot,primary}/`
and `results/u-overhead-new-witnesses-20261019/{source,shmem-closure,verifier-source}/`.
`derived-inputs.zip` retains selected original/lowered/prepared graphs, objects,
authority and both pilot extracts. `units-source.tar.gz` retains the rebuilt
extractor and its exact relative source dependencies. Actual consumed inputs,
sources, raw failures, commands and KVM output remain compressed alongside them;
canonical whole IR, BTF and images are borrowed in place. LLVM 18.1.3/BPF and
the inherited L1 Linux 7.1.8 image retain their approved generic checks and
unchanged 2,048-subprogram/one-million-instruction limits. New compiler/kernel
rules for these prices: **0**. Source annotations added: **0**.
