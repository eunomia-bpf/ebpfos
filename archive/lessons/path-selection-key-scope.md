# A basename or broad parent rule selected the wrong sibling

A component name alone does not identify a path within multiple directories. Adding a parent without the relevant object class can still redirect unrelated siblings.

## What happened

The [2026-06-15 build replay audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w1-release-binary-replay-gap-analysis.md) found keys containing event, cgroup and basename but no parent: src/config.h and deps/foo/config.h were indistinguishable. The [same-day cache guard report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-object-shape-negative-implementation.md) then narrowed a coarse parent wildcard that would rewrite metadata.txt to metadata.txt.local. The real KVM sibling control passed after the ccache-specific guard; raw `results/phase1/20260615T-w4-parent-shape-hardgate/`. One obvious sibling did not prove all valid-shaped decoys safe.

The [June 15 parent-aware implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-parent-aware-namei-abi-implementation.md) repaired this collision with append-only parent context and guest-local st_dev/st_ino keys; existing path/preprocessing gates passed under `results/phase1/20260615T-parent-key-poc/`. It deliberately excluded inode generation from the map key because ordinary stat could not portably reproduce the kernel value. The report limits device/inode identity to per-run use, with mount-instance and reboot stability unresolved. The [survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-parent-aware-namei-abi-survey.md) compared path strings, exposed object pointers, class registries and direct parent identity. Strings add namespace/rename and construction costs; pointers require lifetime/stock access contracts; registries add mapping effort. None of these old hook choices supplies today’s component-owned object model or stock compilation credit.

The later [June 15 valid-shaped sibling repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-valid-shape-sibling-gate-implementation.md) confirmed that filename syntax alone was insufficient: a legitimate 32-byte ccache-style sibling not in the recorded set would also be redirected. It added at most four 64-bit FNV-style component-name witnesses per parent, rejecting larger inputs rather than widening selection. A new map cost more state; a backing-existence test was unavailable because the historical BPF ABI supplied no safe secondary VFS lookup helper. In `results/phase1/20260615T-w4-valid-sibling-structured-oracle/`, a valid-shaped sibling without a .local backing passed an exact 37-byte content comparison. That bounded negative test did not cover every sibling or collision: the name hash was a membership proxy, not a content-integrity proof. General object identity and lifecycle remain current compiler obligations.

The [July 25 application-file-sharing implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-25-sandboxed-application-file-sharing-preflight-implementation.md) repeated the same scope defect in a different workload: v1 passed grant/revoke but keyed grants only by cgroup and component. Review added portal parent device/inode and a same-named unscoped-path control; `results/experiments/application-file-sharing/20260725T-sandboxed-file-sharing-preflight-v3/` passed the narrower two-application oracle. A successful intended-path test alone had not excluded unintended siblings.

## Root cause

The selector’s equivalence classes were broader than the actual filesystem objects and rules intended by the workload.

## Options and trade-offs

Basename keys are cheap but collide. Parent/object-class keys add metadata and lifetime effort while expressing more faithful scope. A version-specific filename guard costs less than a semantic object contract but can miss decoys and later formats. The current compiler must derive identity/authority from actual IR and BTF rather than per-function examples; a namei policy test is neither stock source admission nor a general performance result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual tested scope. The old path-view implementation was retired; this is historical evidence rather than present compiler completion.

## Notice it early

Include identical names under different parents and plausible decoys within the same parent. Verify which actual object the selection means, including lifecycle and inode/device encoding.
