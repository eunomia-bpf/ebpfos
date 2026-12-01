# A map progress counter did not establish loop termination

A bounded fixture can still be rejected when its iteration progress lives in reloadable map storage rather than a local scalar the stock verifier can relate to the loop. Giving part of the source loop to a native effect may make that fixture load, but does not compile the full Linux loop.

## What happened

On 2026-10-02 [d015fc37](https://github.com/eunomia-bpf/ebpfos/commit/d015fc37) and [the SCSI control-drain record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-scsi-control-drain-summary.md) retain earlier map-counter infinite-loop rejection and excessive analysis of a retry-capable private image in `results/m3-vq-drain-20261002/load3/` and `load4/`. The final fixture stages at most three buffers and uses the callback's existing local `len` slot as an ordinal, since that callback does not consume the buffer length. `load6/guest.log` records stock admission and sixteen test-run cases for 0–3 buffers, optional completion and retry inputs. Historical live handling then delegated the lock, callback re-enable retries, arbitrary batches and terminal completion to a native drain effect; `live2/guest.log` records eight source-routed control IRQs. Request queues remained a separate boundary.

## Root cause

The reported rejection concerned progress representation and retry analysis. Inference: repeated external state did not carry a usable decreasing/increasing scalar relation through the verifier. No general proof that maps cannot represent progress follows from these attempts.

## Options and trade-offs

A local ordinal is cheap and valid for this synthetic input because its reused slot has no required length semantics. Reusing a meaningful source length would change Linux. A larger verifier budget violates project rules and would not repair the progress contract. The historical native drain preserved live behavior in its scoped tests but left the actual unbounded loop outside compiled eBPF. Today's compiler must preserve full source work through verifier-visible iteration or faithful compiled continuations, at greater compiler/runtime effort; arbitrary caps and native semantic effects do not fit [the current design](../../docs/design.md). Re-entry cost requires measurement rather than assuming the fixture's short loop predicts performance.

## Decision and rule location

The bounded private-image fixture was admitted in its stated scope; its native effect was later retired. [Design compilation and stock admission](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own full fidelity and unchanged verifier semantics. General queue-drain admission remains open.

## Notice it early

Inspect where the loop carries progress and whether retries reload or reset it. Retain the raw rejection, separate bounded test inputs from live batch limits, and account for every consumed buffer and completion.

## Candidate cleanup cursor, 2026-10-14

The [compiled candidate cleanup/CSVs](../archive/experiments/rt-component-runtime/native-entry/prepare-analysis.md)
repeats the loss of an external counter's bound across a helper call.
`results/rt-candidate-cleanup-20261014-01/` rejects the append at instruction992
(3,609 processed); run02 retains that bound but rejects a release-loop reload
at1041 (3,869). Both logs report unbounded map access with the unchanged
1,000,000 limit. The runtime retains checked local `owned` and `remaining`
cursors across load/close calls, writing each completed close back to the
journal. Its eight slots are owned storage, not a source-work truncation.
Run06 admits the manager (4,848 processed) and releases three programs on an
actual verifier refusal. No analysis or budget changes. A failed close retains
ownership in the C implementation, but this run tests successful closes only.
