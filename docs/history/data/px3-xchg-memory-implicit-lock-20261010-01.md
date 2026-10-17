# Failed XCHG probe build: Linux expands a local current name

Recorded from `results/px3-xchg-memory-implicit-lock-20261010-01/`. This native module attempt stops during host GCC compilation. A local chain cursor named `current` expands to Linux's `get_current()` macro, creating a non-prototype declaration with a conflicting return type and non-lvalue assignments. The [build attempt](px3-xchg-memory-implicit-lock-20261010-01.build-attempt.csv) preserves the actual diagnostics. Original failed source and build inputs remain compressed.

Current assessment: this is host build failure only, with no KVM execution or atomic exchange result. Renaming the cursor to `chain_value` leads to the separately recorded [completed run](px3-xchg-memory-implicit-lock-20261010-02.md). The [producer report](../../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/README.md) covers both attempts; the [macro lesson](../../lessons/linux-current-macro-is-not-a-local-variable.md) records the compiler trap. This failed attempt must not be counted as another successful run.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
