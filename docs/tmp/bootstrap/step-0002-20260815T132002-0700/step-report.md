# Bootstrap Step 0002

Timestamp: 2026-08-15T13:20:02-07:00
Phase: BOOTSTRAP
Current gate: EXPERIMENT real-file provider-chain implementation
Status: in progress

## Recovery And Entry

This step resumes the scientifically approved RQ3 already-open tmpfs-file
experiment from
[`step-0001/experiment-real-file/plan.md`](../step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan.md).
At entry, `docs/user-instruction.md` and `docs/questions-for-author.md` were
reread. The implementation continues the user's full objective: a real running
system plus a mathematical model, with live Linux-owned objects rather than
another subsystem hook or project-created proxy.

The inherited implementation is newer than the completed Step 0001 report.
It now contains a verifier-isolated file-provider mode, an SRCU-routed tmpfs
inode, native-to-BPF V1 state transfer, candidate byte-refinement checks, an
mmap/enrollment race gate, bounded streaming snapshot/delta catch-up, and a
matching bounded TLA+ model. These are uncommitted implementation artifacts,
not yet a reviewed RQ result.

## Current Experiment Boundary

The immediate run is a real KVM preflight for one already-live append-only
tmpfs inode using four stable, independent BusyBox open-file descriptions. It
must demonstrate bounded delta buffering and backpressure, writes captured
during bulk migration, batch-bounded catch-up, a short final replay frontier,
stable identity, byte-exact state, and zero post-cutover native-body calls.
This preflight is dependency/engagement evidence inside the admitted RQ3
experiment; it does not replace the planned full matrix or establish whole-OS
extinction.

## Streaming Preflight Result

The final streaming preflight completed in real KVM at
`results/streaming-v3-kvm-20260815T205139Z` with four vCPUs.  The immutable
artifact hashes recorded by the runner are:

- kernel image: `8f0956e49c735fc9fa5a8b369e367a11135895172d39073866f85f5904a69a9d`;
- initramfs: `0aaab0006463065798343e0b5e171fc22d0659c74ca17015af91d95425ba5221`;
- pinned static BusyBox: `dbac288c29ba568459550a2da9e7ae0ded6b1fc728ee9fad3044c44e62d6ac14`.

The run captured and replayed 5,120 concurrent 96-byte deltas, classified at
enqueue as 565 during snapshot, 456 during import, and 4,099 during catch-up.
It completed 720 controller calls containing exactly one independently
checked nonempty batch, observed 736 total batches, four physical-ring wraps,
a 1,024-entry high-water mark, and four simultaneous producer waiters.  The
four stock BusyBox `dd` processes retained four distinct stable open-file
descriptions and completed all 16,384 writes.  The final POSIX read model,
direct V1 map inspection, sequence/size counters, and whole-image refinement
scan agreed; the runner found no BUG, Oops, panic, or kernel WARNING and
recorded `state=completed`.

Two earlier result directories remain as negative provenance.  They failed
because a zero-work catch-up ioctl was reported as success and the workload
correctly required one batch of progress.  The repair gives a zero-progress
call `EAGAIN`, preserves partial multi-batch success, polls only genuinely
empty rings, and treats `EAGAIN` after observing a nonempty single-owner ring
as a protocol failure.  Both kernel and workload repairs received an
independent read-only APPROVE before the successful rebuild and run.

The source and kernel were deliberately dirty because this is an uncommitted
implementation preflight; the runner records both dirty states and the exact
artifact hashes.  This is not a clean-tree or repeated-trial paper result.
Also, `freeze_tail <= 32` bounds only the final lock-held replay count.  Writes
remain fenced during the full `O(file_size)` byte-refinement scan, so this
result does not establish constant application pause time.

## Next Completion Condition

Implement and independently review the provider-chain step: transfer the same
live inode from V1 to a different V2 schema, execute a fault after an E3
provider has privately mutated its state, fence new admissions, drain already
acquired operations, reconstruct a fresh E4 epoch from retained authority and
the committed E3 suffix, and prove by application history plus raw provider
maps that the faulting operation commits exactly once.  Any oracle or
mechanism repair invalidates its old build and requires a fresh KVM run.

## Architecture And Compiler Audit

The user fixed the terminal condition as zero reachable Linux C and retained
ordinary C/Rust-to-LLVM-BPF as the normal component compilation path. The
comparison with the WebAssembly Component Model and the local
NativeBPF/ReverseSim/KOperation implementations is recorded in
[`literature-20260815T144404-0700/wasm-ebpf-assembly-audit.md`](literature-20260815T144404-0700/wasm-ebpf-assembly-audit.md).
The result keeps canonical eBPF as the implementation format, treats typed
component/state/authority semantics as the architecture, and confines native
instructions to verifier-visible, equivalence-bound scalar leaves. The raw
`native_lab` blob path is explicitly excluded.
