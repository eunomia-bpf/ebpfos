# Worker overlap and weak controls matter in an ordering experiment

The wake-only four-vCPU test observed no lost increments and no weak
store-buffering outcomes, even without barriers. A common worker start
exposed 46 native and 22 compiled weak outcomes over 10,000 trials each; both
barrier variants showed zero. Atomic counts reached 200,000 in both guests;
plain BPF increments lost 67,796 updates. These are finite observations, not
proofs. A clean relaxed control is not evidence for a barrier.

Clang 18 also canonicalized atomic add-zero to atomic OR-zero; the locked
operation remained in BPF. A separate plain fence failed code generation,
confirming the existing fence lesson. Shared locked scratch state would add
contention and is not a universal product lowering. Memory-model requirements
remain in `docs/design.md` P4/P7.
Evidence: `experiments/proto/memory-ordering/README.md`, compressed raw output
in `results/px3-memory-ordering-20261010-01/` and `-02/`.
