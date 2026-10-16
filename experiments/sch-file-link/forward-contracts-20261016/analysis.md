# Guarded native consumers retain their object requirements

**Scheduler230/827 linked (+5);272 total bindings together.** Core89/331,
fair24/87, rt5/42, deadline16/76; swait8/10.
[Every file](files.csv), [all827 originals](functions.csv). No file is complete.

Raw: `results/sch-forward-contracts-20261016-01/`. The C++ argument classifier
now recognizes guarded address equality and fixed embedded-member consumers.
It reuses the existing source NULL-edge and enclosing-layout proofs, then
composes the checked incoming requirement after native/provider binding.
Every caller must supply the matching trusted object or NULL. This grants no
loaded-pointer, lifetime, field-write or context fact. Explicit contracts,
unknown offsets and escapes still refuse. Existing bounded-memory interfaces
remain available to pointer-free consumers. [Meaning and limits](../../../docs/idioms/memory-model.md).

Scan409 distinct prepared/resident objects. The final compiler leaves all267
residents byte-identical and changes seven unlinked objects' contracts; all409
keep identical executable BPF sections. [Class scan](class-scan.csv). Five
actual guarded-consumer classifications advance0→1; the bit-wait helper's
existing requirement is recovered by late composition. [Attribution](attribution.csv).
Both normal and early pipelines pass89 controls, including wrong NULL edges,
wrong member offsets, loaded pointers, explicit untrusted inputs and the bounded
scalar-writer case. [Controls](controls.csv).

Prepare the seven originals through the ordinary compiler/driver again.
Source instruction bytes and owner rows stay unchanged; admission callers
reflect the checked contracts. [Code](code.csv). Replaying the final compiler
on their exact contract-stage inputs reproduces identical bitcode for all seven;
this confirms the artifacts built before the final bounded-memory correction
are also the final compiler's artifacts. [Replay](final-replay.csv).

Two final owned four-vCPU/2GB KVM boots admit/link/restore272, preserve all267
residents and report zero cold-link/controller errors. Positive workload passes;
forced failure fails as intended and restores272. All4,124 entry-byte
observations match. [Arms](arms.csv), [bytes](entry-bytes.csv).
The separate native oracle remains the preceding run's
`results/sch-native-link-20261016-01/baseline-kvm/native/`.
New links: get_wchan, dequeue_task_fair, switched_to_fair, prio_changed_fair,
and swake_up_all_locked. The same native image and existing L1 verifier are
used: Linux7.1.8 build6, LLVM18.1.3/BPFv4, unchanged historical2,048-subprogram
cap. No kernel change, native binding, extra source-body check or whole-image
batch is used. Individual hits, return/state equivalence and per-call costs
remain unmeasured.

Two earlier diagnostic boots lose dl_clear_root_domain while gaining four
others: unnecessary contract strengthening rejects its valid bounded-memory
admission caller. This is retained, corrected and receives no final gain credit.
[Diagnostic arms](diagnostic-arms.csv). An initial fixture also exposed combined
Boolean NULL conditions; the correction reuses the existing proof. A preliminary
scan repeated NULL checks on already-appended test callers; that scan is retained
as diagnostic only. The corrected scan resumes final IR without those extra checks.

P/SC retain dl_server_init's callback argument and __wake_up_bit's opaque key;
U/V retain remaining typed storage, bounds and lifetime obligations.
[Actual arrivals/refusals](arrivals.csv). Unchecked rows retain the preceding
census, explicitly marked in the function CSV. The 272-entry
`current-functions.json.gz` retains all artifact triples; five new triples are
under `artifacts/`. Input, compiler and control archives preserve exact replay
products and final frozen sources. This run adds no manual field annotation.

After feature commit `c12515fb5` was pushed, all four archives passed readback
and the sole SCH build tree was removed. All272 artifact triples remain present;
zero SCH build trees remain. [Retirement](retirement.csv). Borrowed builds and
the prior execution image remain untouched; no reclaimed-byte claim is made.
