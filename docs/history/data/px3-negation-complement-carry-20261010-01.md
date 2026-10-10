# Failed native negation control build

Recorded from `results/px3-negation-complement-carry-20261010-01/`. GCC 13.3.0 attempts a native module against frozen `b809cfaaf37b` kernel build inputs. The source edit retains an obsolete macro body; [compiler diagnostics](px3-negation-complement-carry-20261010-01.diagnostics.csv) and the [attempt summary](px3-negation-complement-carry-20261010-01.attempt.csv) identify a pre-guest build failure. No KVM execution occurs in this run.

The [macro-boundary lesson](../../lessons/macro-edit-retained-obsolete-body.md) records that toolchain trap. Corrected source is measured only in the separate [second run](px3-negation-complement-carry-20261010-02.md); its later outcome cannot supply this failed attempt with native observations.

Current assessment: build diagnostic only, retaining the failure honestly. It establishes no NEG/replacement equivalence, compiler lowering, stock verifier verdict or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
