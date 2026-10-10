# Collecting every flag did not complete remote streaming stores

Completion collection has its own machine semantics. A collecting CPU's
fence and a different count representation cannot substitute silently for
the ordering effects on the CPUs that performed the source stores.

On 2026-10-10 PX3's
[three-writer native control](../../experiments/proto/multi-cpu-completion-order/README.md)
ran 90,000 trials / 2,160,000 word observations in one four-vCPU KVM guest.
Three remote CPUs warmed an owned alias to allocated page A; CPU 0 changed
its PTE to allocated B and requested work through a shared flag. Each writer
invalidated, streamed eight words to a disjoint part of A's retained direct
alias, then release-published its own completion flag. CPU 0 acquire-loaded
all three flags before reading the complete A snapshot.

That collection exposed 14,986 stale trials / 358,013 zero words in 15,000.
Adding MFENCE on CPU 0 after collection still exposed 14,912 / 354,090. In
14,941/14,758 respective trials each writer had at least one stale word;
45/154 had only a subset of writers stale. All nonzero words matched the
trial generation. All three producers can therefore have outstanding words when
collection finishes.

SFENCE on every writer before its flag produced zero stale trials in 15,000.
Moving INVLPG after the streaming stores also produced zero. Replacing the
three flags with a shared atomic decrement, observed at count zero, produced
zero; its native instruction is LOCK DECL. An ordinary-store control was
also clean. Disassembly retains the collector's MFENCE, writer SFENCE,
INVLPG positions and locked decrement. All common cleanup drains run only
once the complete reader snapshot has been acknowledged. Later alias probes
read B in every trial; both pages stayed allocated. No SMP callback API ran.

The compiler must retain source atomic and fence effects in addition to the
numeric completion result. Decomposing a shared locked count into separate
release flags changes the tested ordering of streaming stores, even though
each version collects all three producers. A reader-side full fence did not
repair that difference in this control. The shared count has contention on
one word; no isolated instruction cost was measured. These observations
extend [single-writer publication](non-temporal-stores-before-completion.md)
and [invalidation position](invalidation-position-versus-store-completion.md).
[Design P4/P8](../design.md) owns faithful lowering; no product rule changed.

Scope: native GCC 13.3.0, existing Linux #63 / AMD EPYC 7R12 KVM, no BPF
compiler/verifier/JIT or compiled component. Zero stale observations provide
no universal minimum fence, multi-target hardware-IPI completion or
reclamation proof. The direct alias ensures A remains the destination;
no freed page is accessed. Raw `results/px3-multi-cpu-completion-order-20261010-01/`
remains compressed. The linked README and adjacent
[74-row CSV](../../experiments/proto/multi-cpu-completion-order/measurements.csv)
retain every batch, first stale snapshots, CPU/mapping data, zero guest exit,
watchdog notice and the original archive-decoder failure. Exact shutdown
insertion removal recovered the archive with full gzip checksum validation;
original console and recovery metadata remain. No guest was rerun.
[AGENTS.md](../../AGENTS.md) owns execution evidence.
