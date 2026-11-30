# Scalar global input and the memory-bit index limit

| Rule / check | Functions newly admitted | Differential test |
|---|---|---|
| Candidate: treat a scalar global as one fixed array cell and refine its lifted index to zero | **Withheld; zero WK credit.** Actual `test_taint` admits in the scoped candidate, but memory BTQ can select neighboring words beyond the named operand. | 4,096 separate native/eBPF KVM pairs match for bits **0–63 only**; this restricted domain cannot validate the candidate's wider behavior |
| Shipped diagnostic: initialize a cloned mutable integer global from an input word in both drivers; retain exact empty compiler barriers | No compiler admission claim | 64 bit positions × 64 taint words; 3,528 zero and 568 one results; every result also matches `(word >> bit) & 1`. Native source instructions match the canonical selected body exactly. |
| Host diagnostics | No kernel claim | Driver: 1,562 matching cases, including 512 scalar-state cases. Candidate: 666 matching cases, repeat stable, wrapping/partial/escape exclusions retained. |

Canonical stock Linux 7.1.8 #10 rejects the baseline at map offset 536870904
(rc −13, 18 processed instructions) and independently admits the candidate
(rc 0, 17 processed, two globals). Translated program sizes are 24 and 19
instructions. These are real scoped results, **not a shipped compiler fix**.
The source uses indexed memory BTQ; the existing [neighboring-word and fault
control](../proto/archive/native-abi/bit-index-page-boundary/analysis.md) establishes why changing
its word index cannot follow from the named global's size. No out-of-domain
candidate execution or whole-image round ran.

The native oracle runs separately in canonical #10; eBPF execution uses the
existing test-run-enabled #108 image, four vCPUs each. LLVM 18.1.3 targets BPF
v3. Input bit masking and mutable-state initialization are diagnostic caller
code; the independently checked candidate global receives unrestricted
prototype arguments. Verifier semantics and limits are unchanged. Pointer
contracts and per-CPU lowering remain held/untouched.

[Key data and archive audit](SINGLE-WORD-BOUNDS-CONTROL-20261010.csv),
[all restricted paired cases](SINGLE-WORD-BOUNDS-CONTROL-20261010-cases.csv).
Raw: `results/v-singleword-bounds-20261010/`, compressed as
`results/v-singleword-bounds-20261010.tar.gz`. It retains the initial premature
constant-fold assertion and the scoped assembly attempt missing the required
BTF environment. Final compiler stages, host checks and all three KVM guests
complete. Canonical IR/BTF/images are referenced in place.
