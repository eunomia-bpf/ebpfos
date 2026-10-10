# Active GS state is distinct from privilege

A minimal native KVM guest executed 64 SWAPGS instructions without changing
CPL 0. GS reads alternated between two mapped bases and the final base matched
the initial one. Kernel privilege alone did not identify the active GS owner.
An extra swap can preserve memory bounds while selecting the wrong owner.
The nine warm batches measured 48.807 median virtual TSC ticks per pair,
not core cycles or product JIT cost.

This is a machine-state control, not an NMI or actual hardware-entry test.
Entry/context contracts remain in `docs/design.md` P7/P8.
Evidence: `experiments/proto/swapgs-entry-state/README.md`, compressed raw
output in `results/px3-swapgs-20261010-01/`.
