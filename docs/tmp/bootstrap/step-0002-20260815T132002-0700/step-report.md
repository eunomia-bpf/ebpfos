# Bootstrap Step 0002

Timestamp: 2026-08-15T13:20:02-07:00
Phase: BOOTSTRAP
Current gate: EXPERIMENT real-file provider-chain implementation
Status: completed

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

## Stage-B Provider-Chain Result

The final dirty-tree mechanism preflight completed in real KVM with four vCPUs
at `results/stageb-recovery-kvm-fix13-logretry-20260816T001521Z`.  The runner
recorded `state=completed`, exit code zero, empty stderr, and no kernel BUG,
Oops, panic, or WARNING.  The exact artifacts were:

- kernel image: `b6c3ddf66ccdc21271b0d6e445e4c66c945e6870d2b11ab48016b4c6fa571f8d`;
- vmlinux: `6525ba2cb7206c62a9feba27e2be003979f04410909fe5bd5e7928edfc23d5ae`;
- initramfs: `fb70d55ff3a63d315615217828ce122b761f147b93dab093c4242f033736a74b`;
- faithful V2 ELF: `69de64e7c061e57efc9ad51ec9c5c22302cd377fdb1ed135416d576ba91863bc`;
- faulting E3 ELF: `186282a1541a114344a5b40f6f79425e9bba004485d8ce6836a5080933e48624`;
- V2 source: `8ec5a7a7c7d991b77367f0f828c6d1bcc681f248aa9115d896e8043f0c4bb0fd`;
- streaming oracle: `0c89c5d1f1ead1a84d750db9d0b91e8778fcb04766fd21179a527cd9af1e6ff7`;
- ELF loader: `0a1145e98ee3efb09867065e0a1cec89df75937c70f8e2ec4dbf8002d87be4d6`;
- pinned BusyBox: `dbac288c29ba568459550a2da9e7ae0ded6b1fc728ee9fad3044c44e62d6ac14`.

The same already-open tmpfs inode and four unmodified BusyBox `dd` processes
with distinct stable open-file descriptions crossed native C, V1, faithful V2
(E2), faulting V2 (E3), and a fresh faithful V2 recovery provider (E4).
Provider IDs advanced `56 -> 57 -> 58` and epochs advanced `2 -> 3 -> 4`.
The fault and retry retained invocation ID 8705; acquisition IDs ordered
`1 < 2 < 161`; `fence_acquire - fault_acquire`, committed suffix, frozen
suffix, and replayed suffix were all exactly one.  The E3 provider made two
attempts: one committed pre-admitted write and one fault with no canonical
commit.  Raw E2, E3, and E4 maps, the POSIX byte history, sequence counters,
the forensic record, and the final digest all agreed.  E4 remained readable
after explicit recovery-evidence retirement, while native tmpfs read/write
body counters stayed frozen.

The workload also retained the streaming stress from the previous result:
16,384 writes, 5,120 captured/replayed/verified deltas, four ring wraps, a
1,024-entry high-water mark, 57 backpressure events, and four waiters.  The
oracle compares route, inode, device, file cookie, mode, ownership, flags, and
file credentials across every epoch; the pass is not inferred only from the
printed markers.

The verifier repair history is preserved under `results/stageb-recovery-kvm-*`.
The final V2 checksum uses sequential 32-byte blocks plus a bounded tail while
preserving full-input FNV semantics.  The fault window uses one input-fed,
nonzero variable division in each of 16,384 volatile iterations.  The target
verifier accepted it after processing 910,726 instructions.  Its diagnostic
log required 22,126,692 bytes, so the loader now retries only an `ENOSPC` load
whose kernel-reported `log_true_size` strictly grows and remains at most 64
MiB.  Every other condition fails closed.

Two independent local reviewers plus separate Grok and Kimi CLI reviews
returned PASS on the result and loader path.  Grok noted that the printed
streaming marker omits the inode number even though the guest oracle compares
it internally; this is a provenance-presentation limitation, not a missing
runtime check.  The kernel implementation was committed and pushed to
`eunomia-bpf/ebpfos-linux` as `4c43e97e7d74`.

## Formal Gate

TLC 2.19 completed the bounded epoch, streaming, and recovery models with no
errors: 2,620, 2,025, and 26,052 distinct states respectively.  Coverage
exercised every named recovery action and both race/full witnesses.  All 21
deliberately broken epoch, streaming, and recovery mutants were rejected by
their intended invariants.  These are bounded safety results, not a proof of
liveness, crash durability, or C-to-model correspondence.

## Component-Compiler Gate

The component-compiler MVP keeps the ordinary restricted-C-to-LLVM-BPF path.
Its hermetic host-admission gate pinned canonical policy
`e3b89623146b7ddc1468a31148d37c90d93b60aa470e8cd82f1959a06df30be9`,
V1 ELF `62be096f1fd1f2fe6ba7c03994264481ef1e7af9c776550c22b0fd79ba24c159`,
and V2 ELF `8912e35cf545b4011044029db6a313814ce4bfce716b3a2356d52a05243b0f89`.
All 18 source origins matched, both dependency closures stayed inside the
private snapshot, and 38 positive/negative tests plus two byte-identical full
generations passed.  This is a host package gate; independent kernel-side
policy/package enrollment remains future work.

## Evidence Boundary And Next Node

This result establishes the load-bearing mechanism for one real Linux-owned,
append-only tmpfs object.  It does not establish arbitrary POSIX metadata,
multiple coupled subsystem replacement, crash persistence, constant pause
time, or whole-OS Linux extinction.

The required clean-tree reproduction completed at
`results/stageb-clean-e3d0114-20260816T003504Z` after publishing the runtime
and compiler commits.  The runner bound the run to superproject
`e3d0114427e3797d53066331188f5212ea7835c4` and kernel
`4c43e97e7d74d8ffd142ceba6ea9fd1f572a86af`, with both `dirty=false`.
Its fresh artifacts were kernel image
`36a285759e0c684b6217a9899188e59688cbd5ce49bb8e7a513a5df058eca206`,
vmlinux `065c8d49ddff7a16b9993c954bb20b86b49cd78064d34efae2edc7d1a7557016`,
and initramfs
`3c80519fa1214f639d83ca3e533de3d8616e762c38da676c6511191aac161f7d`.
The V2 and E3 ELF hashes remained byte-identical to the dirty-tree preflight.

The clean run again completed all 16,384 BusyBox writes and all mandatory
markers with empty stderr and no fatal kernel diagnostic.  A different real
schedule admitted two E3 writes between marker publication and the admission
fence: acquisition IDs ordered `1 < 3 < 161`, and committed, frozen, and
replayed suffix lengths were all exactly two.  There were three E3 attempts
(two commits plus one fault), one fault, no coalesced fault, and one successful
same-invocation E4 retry.  This non-identical schedule strengthens the
mechanism result without being represented as a repeated-trial performance
matrix.  The next research node must expand from this single-object foundation
to a coupled component graph and kernel-enforced package admission.
