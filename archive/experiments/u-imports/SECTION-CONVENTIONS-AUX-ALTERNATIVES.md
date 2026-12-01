# Auxiliary x86 alternatives (2026-10-03)

The section pass now interprets the pinned `_static_cpu_has()`
`ALTERNATIVE_TERNARY` expansion. Its two `alt_instr` entries select either
the empty fallthrough or a jump to the no-feature block. For a constant bit
in the recorded four-vCPU feature vector, the pass replaces the `callbr`
with that branch and repairs its PHI edges. Unknown bits keep the original
form. This handles the section convention; it does not lift a new x86 opcode.
The feature-vector SHA-256 is in the canonical run's `inputs.json` build key.

The pinned whole-image inventory has 570 auxiliary/symbolic alternatives:
393 known absent bits, 57 known present bits, and 120 bits absent from the
feature vector. The rule can decide the first 450. A verifier check on
extracted real IR confirmed both an absent-bit (`la57`, bit 528) and a
present-bit (`xsave`, bit 154) branch. Focused tests also execute the two
selected branches natively and leave an unknown bit unchanged. These tests
exercise the transformed CFG; they are not differential execution of the
original boot-patched inline assembly.

The complete paired 999-function matching-image run used the same optimized
IR, feature vector, bound pairs, KOperation table, and pinned P plugin as the
preceding nested-alternative run. Clang/LLVM was 18.1.3. Three real four-vCPU
KVM guest batches completed with begin/end markers.

| Run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Prior nested-alternative pass | 257 / 999 | 94 / 999 |
| Auxiliary-alternative pass | 259 / 999 | 94 / 999 |

The two newly compiled roots, `down_read_trylock` and `_raw_read_lock`, have
no auxiliary alternative site. Only `free_frozen_page_commit` and
`mm_free_global_asid` in this direct-root set contain this form (three sites
total); both still fail on other unmapped inline assembly. Thus the measured
aggregate moved **+2 compiled / 0 admitted**, while the causal change for
auxiliary-alternative roots was **0 compiled / 0 admitted**. Raw coverage,
form inventories, compiler logs, and guest verifier logs are under
`results/u-sections-20261003/canonical-aux/`.

Synthetic-entry admission is not live compiled execution. Arena isolation
is not verification. The remaining alternative forms share an exception
table or have unknown CPU features; static calls are workstream I's work.
