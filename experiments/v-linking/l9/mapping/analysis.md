# Per-view mapping without deferred instrumentation

Question: does the per-view mapping route preserve an operation's selected
versions after removing the inherited compiler-inserted callback calls?

Setup: a Linux 7.1.8 source input based on committed kernel `da9bb376`, with
LINK's uncommitted mapping changes. Clang/LLVM 18.1.3 builds the image with
`CONFIG_EBPFOS_AUTOBIND=y`. The build applies no source pass and does not build
the inherited deferred-binding protocol. Kernel and module BTF use the distinct
prepared pahole v1.31 binaries recorded in `config.json`. Replacement bodies
are source-built staged Native diagnostics, not verified eBPF.

The existing task boundary composes the selected pointer and existing ftrace
entry changes. Rules affecting different bytes on one page compose together.
The mapping retains its decision through retirement. This experiment removes
the unused separate-mm snapshot and retains no capture/enter/leave protocol.
It adds no NOP padding or entry reservation.

The real KVM guest mounts ext4 and runs separate container contexts over shared
file, inode and socket objects. The selected context reaches changed ext4,
socket and scheduler methods. Stored table addresses stay stable. Rule removal
restores the original behavior. The mapping arm does not queue deferred work;
the full acceptance arm queues it and checks inheritance separately.

| Control | Result |
|---|---|
| Focused BTF storage and holder unit controls | Pass |
| Separate Native real-path control | Pass |
| Cold operations-map storage control | Pass |
| Synchronous method selection, composition and rollback | Pass |
| Mapping-arm final module removal | Pass |
| Queued work inherits the selected decision after removal | Fail: work uses the Native choice |

Raw output is under `results/autobind-l9/mapping-deferred-scope-kvm/`. The
controller now closes its unused socket endpoint after forking, so a failed
child cannot leave the parent waiting on its own reference. The full acceptance
failure is retained and has not been reclassified as a pass.

Limits: deferred inheritance fails. Dynamic object-specific decisions,
publication of every private holder and broader paging support remain open.
Legacy owner handoff still exists for its explicit uses. Removing the compiler
hooks does not establish a whole-kernel instruction proof. No coverage or
performance measurement was run.

Conclusion: synchronous per-view selection works in this focused experiment,
but the operation-consistency requirement is not met. The mapping activation
changes remain uncommitted. The instrumentation implementation and its tests
are set aside outside the repository. L9 is not complete; L5 has not started.
