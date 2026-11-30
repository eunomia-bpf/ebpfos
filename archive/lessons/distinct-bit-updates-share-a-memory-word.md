# Distinct bit updates still share a memory word

Different logical bits can interfere through the same native memory word.
Checking only each returned old bit can miss lost updates even when every
returned carry is correct.

## What happened

On 2026-10-10 [d73a31862](https://github.com/eunomia-bpf/ebpfos/commit/d73a31862)
published the native control and its complete [trial CSV](../../experiments/proto/archive/native-abi/bit-update-shared-word/measurements.csv).
The [bit-update prototype](../../experiments/proto/archive/native-abi/bit-update-shared-word/analysis.md)
executes 1,536 native four-worker trials / 6,144 BTS/BTR/BTC operations in
a real KVM AMD guest. Workers select either one common bit or four distinct
bits in an aligned ordinary RAM word. Independent analysis compares every
final word and returned carry with all 24 indivisible worker orders.

One unprefixed BTR trial clears distinct bits 0–3 from initial `1111` yet
finishes at `1001`, retaining bits 0 and 3. All four workers return CF=1,
the correct old value of their own bit. Checking carry alone would miss the
two absent clears. Two unprefixed shared-bit BTC trials finish at one after
four toggles and return only one CF=1, instead of the two in a serial order.
All 768 LOCK trials fit a complete order. The remaining 765 unprefixed
trials also fit; that bounded sample does not grant them atomicity.

## Root cause

Logical disjointness of selected bits does not imply independent memory
updates. The compiler's shared memory effects must retain the instruction's
actual access and update contract. Opcode, LOCK prefix and old-bit result
must stay together; replacing an unlocked source with LOCK changes its
effects, while a void replacement loses carry. The
[primary instruction reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=244)
specifies old-bit CF and LOCK atomicity; the existing
[unlocked carry contract](unlocked-bit-carry-contract.md) records the compiler
binding obligation. This prototype adds a measured shared-word counterexample,
not a product fix or a general concurrency proof.

The README analyzes `results/px3-bit-update-shared-word-20261010-01/`;
its adjacent [CSV](../../experiments/proto/archive/native-abi/bit-update-shared-word/measurements.csv)
retains all trials, carries, timing windows and verdicts. All guards,
unrelated bits and context checks pass. Compressed raw remains retained.
No BPF admission, replacement, other width, fault or interrupt execution was
tested. Timings include instrumentation and outlier causes remain untraced.

The guest was four-vCPU/512-MiB KVM with QEMU 8.2.2, native Linux
`b809cfaaf37b-dirty #63`, GCC 13.3.0/GNU ld 2.42 and AMD EPYC 7R12.
Workers were bound before wakeup and joined before removal; the start
rendezvous does not force overlap within an instruction. Only CF was measured.
[Setup, disassembly and complete observation scope](../../experiments/proto/archive/native-abi/bit-update-shared-word/analysis.md).

## Options and trade-offs

These alternatives are inferred. Treating disjoint bit fields as independent
writes reduces analysis effort but misses the measured word interference.
Splitting the source operation into load/change/store would require its own
observable-interleaving and carry argument; no software expansion was tested.
Adding LOCK prevents the observed losses in these controls but changes an
unprefixed source's semantics and cannot be a fidelity repair. Retaining the
source opcode, prefix, indexed word and old-bit result costs a fuller memory
contract and fits [Design P1/P4 and KOperations](../../docs/design.md). A suitable
compiled lowering still needs stock permission for the actual memory access
and source synchronization; no admission follows from these native trials.

Comparing complete memory and returned bits against all 24 orders takes more
oracle effort than checking CF alone, but catches this observed failure.
Operation windows include dispatch, clocks, SETC and contention, sometimes
with zero resolution; they select no fastest lowering or native/BPF overhead.
[Measured limits](../../experiments/proto/archive/native-abi/bit-update-shared-word/analysis.md).

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/bit-update-shared-word/analysis.md)
retains the complete word/carry histories and explicit LOCK controls.
The [unlocked carry contract](unlocked-bit-carry-contract.md) owns the
existing compiler binding obligation; this lesson adds the shared-word
counterexample, not a new product fix. Design Compilation and Safety require
preserving all source effects and unchanged verifier limits.

## Notice it early

Use different bits in one word as well as one shared bit. Compare the complete
word and every old-bit return together, preserving all compatible orders
rather than inventing one unique order. Retain successful unlocked trials
without treating their bounded absence of loss as an atomicity proof.
[Full trial data](../../experiments/proto/archive/native-abi/bit-update-shared-word/measurements.csv).

## Related lessons

[Shared XADD tickets](memory-xadd-needs-lock-for-shared-tickets.md),
[implicit XCHG locking](memory-xchg-is-atomic-without-lock-prefix.md),
[instruction effects](machine-flags-and-atomicity.md).
