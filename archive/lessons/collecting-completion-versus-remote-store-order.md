# Collecting every flag did not complete remote streaming stores

Completion collection has its own machine semantics. A collecting CPU's
fence and a different count representation cannot substitute silently for
the ordering effects on the CPUs that performed the source stores.

## What happened

On 2026-10-10 PX3's
[three-writer native control](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/analysis.md)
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

[a02f9d0a](https://github.com/eunomia-bpf/ebpfos/commit/a02f9d0a) publishes this control and CSV. Native Linux 7.1.8 #63 used GCC 13.3.0/GNU ld 2.42 and four vCPUs/512 MiB on EPYC 7R12 KVM. Each of six modes ran 15,000 trials; the source/disassembly retains actual store, fence and decrement positions. [Identity and raw scope](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/analysis.md).

## Root cause

The compiler must retain source atomic and fence effects in addition to the
numeric completion result. Decomposing a shared locked count into separate
release flags changes the tested ordering of streaming stores, even though
each version collects all three producers. A reader-side full fence did not
repair that difference in this control. The shared count has contention on
one word; no isolated instruction cost was measured. These observations
extend [single-writer publication](non-temporal-stores-before-completion.md)
and [invalidation position](invalidation-position-versus-store-completion.md).
[Design P4/P8](../../docs/design.md) owns faithful lowering; no product rule changed.

## Options and trade-offs

Separate flags distribute completion storage but the tested release/acquire sequence leaves streaming stores outstanding. A collector MFENCE adds work and still exposes stale words here. Writer SFENCE before each flag, stores before INVLPG, and the shared LOCK DECL count are measured clean variants, each with distinct source effects; zero observations do not establish a universal sufficient/minimal protocol. A locked shared count serializes updates to one word and may add contention, but no cost ranking was measured. Retaining the source atomic/fence operation costs compiler effort and fits faithful Linux lowering; substituting a numerically equivalent collection loses those observed effects. None of this native evidence establishes stock admission or safe reclamation. [Six-mode comparison](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/analysis.md), [design P4/P8](../../docs/design.md).

## Decision and rule location

[Design Compilation and KOperations](../../docs/design.md) owns faithful store, atomic and fence lowering. This prototype changes no product path, verifier rule or budget. The source's completion protocol remains the operation to preserve, with hardware-IPI and reclamation obligations explicitly untested. [Control scope](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/analysis.md).

Scope: native GCC 13.3.0, existing Linux #63 / AMD EPYC 7R12 KVM, no BPF
compiler/verifier/JIT or compiled component. Zero stale observations provide
no universal minimum fence, multi-target hardware-IPI completion or
reclamation proof. The direct alias ensures A remains the destination;
no freed page is accessed. Raw `results/px3-multi-cpu-completion-order-20261010-01/`
remains compressed. The linked README and adjacent
[74-row CSV](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/measurements.csv)
retain every batch, first stale snapshots, CPU/mapping data, zero guest exit,
watchdog notice and the original archive-decoder failure. Exact shutdown
insertion removal recovered the archive with full gzip checksum validation;
original console and recovery metadata remain. No guest was rerun.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.

## Notice it early

Record each writer's stale words as well as the aggregate completion result, and inspect what publication actually emits. Check whether fences run on the producer or only the collector, and ensure cleanup drains occur after the reader's full snapshot. All three writers could remain stale after successful collection here; collecting every flag was not missing a producer. [Per-writer and batch extract](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/measurements.csv).

## Related lessons

[Instruction position and stores](invalidation-position-versus-store-completion.md), [streaming-store publication](non-temporal-stores-before-completion.md), [scratch contention](locked-barrier-scratch-false-sharing.md), [callback acknowledgment versus completion](async-csd-reuse-overlaps-callbacks.md).
