# A pipe-buffer move changes binding ownership without get or release

Watching reference callbacks can miss a future call target moving to another
queue. A source-only rebind and grace period cannot retire that stored target.

## What happened

On 2026-10-10 [105be4075](https://github.com/eunomia-bpf/ebpfos/commit/105be40756d8533617f50509c58f339b04af8dba)
published the native transfer control. Its [analysis](../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md)
retains Linux 7.1.8 build #63, GCC 13.3.0, GNU ld 2.42 and QEMU 8.2.2;
no BPF compiler, verifier or JIT ran.

The [native KVM prototype](../../experiments/proto/archive/process-versions/splice-operations-transfer/README.md)
used real pipe-to-pipe `splice` with counting tables that delegate to Linux's
original methods. All 24 whole-buffer moves emptied the source and retained
its page, flags and old operations at the destination without entering get
or release. All 48 partial transfers entered get once, left a source suffix
and cleared the destination merge flag while copying the stored binding.

After source-only handling, source drains/closure, native `synchronize_rcu`
and a 3 ms hold, all 36 destinations still entered old methods: 60 confirm
and 36 release entries. The 12 whole-buffer cases did this without any get
entry announcing the earlier change of queue. The 36 controls that edited
the destination explicitly entered new methods instead. All byte histories
matched: 98,880 bytes and 144 EOFs. All method tables stayed resident.

This adds a transfer obligation to the
[copied-descendant observation](px1-tee-descendant-retirement.md). Watching
reference acquisition/release alone misses a whole-buffer move: the source
buffer disappears while its binding is stored in a different queue. Effect
ownership and rebinding must follow moves as well as copies. A split also
leaves two independent stored targets, so rebinding a remaining source
cannot update the transferred prefix. Grace periods do not change them.

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md)
cover both `results/px1-splice-operations-transfer-20261010a/` (client build
failure, no guest) and `results/px1-splice-operations-transfer-20261010b/`
(72 passing KVM cases), with compressed raw retained. Edits had no concurrent
pipe users; no compiled eBPF replacement, concurrent publication or old-code
unloading is demonstrated. The safety obligations remain in
[the design](../../docs/design.md).

## Root cause

Linux's whole-buffer `splice_pipe_to_pipe` copies the buffer to the other
queue, clears source `ops` and advances its tail without reference callbacks.
The partial branch calls `get` and leaves two buffers with independent stored
bindings. Later reads call the table in the buffer they actually access.
The [source-backed analysis and 77-row CSV](../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md)
retain these observations, including the initial pre-guest build failure and
one exact console insertion. A grace period completes earlier readers; it
does not rewrite future targets in a live destination.

## Options and trade-offs

These design options are inferred from the native control. Rebinding only the
source is cheap but misses both full moves and transferred prefixes. Following
all live stored targets preserves the call ownership requirement, with object
discovery, synchronization and migration effort; this sequential test does not
implement that concurrent protocol. A stable typed export could keep a shared
binding, at the cost of its ordinary call/indirection mechanism and a proof
that effects and data ownership remain correct. Keeping old code resident
avoids premature retirement but consumes memory and postpones replacement.
Replacing zero-copy transfer with copying adds cost and can change file-page
alias behavior: all file-backed destinations here observe the later `@` write.
[Design Components and Switching](../../docs/design.md) requires ownership of fields,
typed exports and safe retirement. Stock acceptance of eventual compiled
accesses/calls remains separate. Native syscall/grace timings measure neither
compiled switching pause nor ordinary-call overhead.

## Decision and rule location

The existing [switching design](../../docs/design.md) owns future stored targets and
retirement. The [probe](../../experiments/proto/archive/process-versions/splice-operations-transfer/probe.c)
compares source-only handling with edits to every live buffer under pipe
mutexes. All tables remain resident, with no concurrent pipe users; no
whole-kernel discovery or unloading proof is established.

## Notice it early

Test full moves separately from splits/copies. Capture both queues immediately
after transfer and call the destination after source drain, closure and grace.
Compare complete byte histories and stored bindings, not just callback counts.
Retain initial host failure separately from the successful guest.
[Measured snapshots and method entries](../../experiments/proto/archive/process-versions/splice-operations-transfer/measurements.csv).

## Related lessons

[Copied descendants](px1-tee-descendant-retirement.md),
[spliced page ownership](px1-spliced-pipe-page-ownership.md).
