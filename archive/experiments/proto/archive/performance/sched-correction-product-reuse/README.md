# Reuse adjacent quotient-correction products

Question: can the compiler replace the repeated `(q-1)*v0` correction products
with the existing `q*v0-v0`, reducing arithmetic and spills?

Setup: generic C++ LLVM transformation of the retained shared-decision scheduler
component, LLVM18 BPFv3, ordinary KVM verifier/JIT dumps, full native/JIT/caller
instruction comparison and separate native/BPF arithmetic execution. No timings.

Result: `cputime_adjust` loses two IMUL sites, seven instructions and30 JIT bytes
(369→362 instructions,1197→1167B). Stack accesses fall25→20 and slots10→9.
All source effects and safety checks remain. Freezing only the repeated factor
preserves LLVM undefined-value semantics without the extra register pressure
of freezing both inputs. The deliberately broken no-freeze control fails.

What it teaches: reuse cheap adjacent arithmetic across corrections, and freeze
exactly the operand whose use is duplicated. Extra freezing is semantically
safe but can cost real instructions/spills. Counts do not establish a speedup.

[Analysis](analysis.md), [small result table](selected.csv),
[every instruction](instructions.csv), [machine edits](machine-edits.csv),
[U/V/P/RT handoff](handoff.md), [semantic control](undef-control.csv).
Raw: `results/proto-sched-correction-product-reuse-20261016-01/`.

Reproduce from the repository root: `run.py --out results/<fresh-run> --stage
build`; `dump` for forms `shared`/`reuse`; `math` for `native`/`base`/`reuse`;
`switch --form reuse`; then `report.py --out results/<fresh-run>`. Use at most
two guests at once. `shape` rebuilds only this prototype after the baseline.
Canonical IR, BTF and images stay in place; owned `.build` trees0.
The retained image's historical2048-subprogram cap is unchanged; these are
diagnostic admissions pending coherent upstream256-cap replay.

Finished raw was retired after push and zero readers; [record](cleanup.md).
