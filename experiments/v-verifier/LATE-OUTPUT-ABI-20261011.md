# Late register outputs, October 11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Share an untied, non-early-clobber register output with a memory-input address | Pending WK’s next containing full run; scoped compiler gain: `copy_from_kernel_nofault` (0→1 emitted) | 8,192 separate-native/eBPF KVM pairs, zero six-word differences; four load widths, 8,000 distinct six-word tuples. |

WK `175901` ranks this uncompiled core callee behind 12,277 compiled originals
(overlapping source reach, not admission gain). Matched compiler snapshots differ
only in the two rule headers: the complete original goes from incoming-R8
rejection to an 89-slot BPF object; assembly sites lower 5→8, unresolved 3→0.
Incoming recovery state remains the actual allocated input register. Early-clobber,
tied outputs and indirect-output addresses retain their distinct obligations.
No original-body load or whole-image batch ran here; frozen WK `175901` predates
this rule. The earlier four V repairs remain admitted in WK `145603`;
`is_x86_event` remains open for its unchecked construction-phase pointer.

Six affected host methods pass. The 79-method suite has twelve failure instances
also present in baseline, with no candidate-only failure. The representative
independently admits four readers plus its driver (106 BPF slots, 119 processed
instructions). LLVM 18.1.3; separate canonical native Linux (`b068d04e…`) and
approved L1 `3fde97bea` (`2cb639d4…`), four vCPUs each. Its source NULL guard and
owned eight-byte inputs check bounded reads; arbitrary-address fault execution
remains untested. Raw retains the failed output-address sharing, ill-typed
recovery select, unguarded input and source/BTF-name checks. [Key CSV](LATE-OUTPUT-ABI-20261011.csv).

Raw `results/v-late-output-abi-20261011/raw.tar.gz` preserves compiler snapshots,
scoped stages, generic control, failed attempts and complete KVM traces;
canonical IR/BTF/images are referenced in place.
Archive SHA-256 `7b1a188a7cd9c5c43b508be99981e618c6433cc06da06dde5a758447fc9985fb`; 35904903 bytes.
