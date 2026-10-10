# Distinct bit updates still share a memory word

The [bit-update prototype](../../experiments/proto/bit-update-shared-word/README.md)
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
its adjacent [CSV](../../experiments/proto/bit-update-shared-word/measurements.csv)
retains all trials, carries, timing windows and verdicts. All guards,
unrelated bits and context checks pass. Compressed raw remains retained.
No BPF admission, replacement, other width, fault or interrupt execution was
tested. Timings include instrumentation and outlier causes remain untraced.
