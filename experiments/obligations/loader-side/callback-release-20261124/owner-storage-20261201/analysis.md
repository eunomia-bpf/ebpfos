# Existing owner storage and request handoff

The frozen image supplies explicit decision/cache primitives. The retained ext4
package does not contain the generated object-side storage described below.
Completing an application request handoff still requires an owner integration;
calling a saved function pointer alone does not install its originating
composition.

The host reader completed with return code 0 in 5.228816 seconds after its CLI
dry run returned 0. It started no guest, producer, job, compiler or loader;
CC/LD/AR were 0/0/0. Both current image SHA-256 values equal those recorded by
2540/2541. Kernel source remains at c6426300d83284b1a41d6fc039ca20944912e017.

| Observation | Native | AOT |
|---|---:|---:|
| Exact selected livepatch shadow FUNC symbols | 0 of 3 | 0 of 3 |
| Exact selected PLT request/handoff FUNC symbols | 0 of 4 | 0 of 4 |
| Exact selected explicit owner FUNC symbols | 10 of 10 | 10 of 10 |

`results/image-symbols.csv` lists every selected name, address and extent.
`configs.json` retains actual lines: HAVE_LIVEPATCH=y, PTVIEW=y, AUTOBIND=y,
PLT explicitly unset, and no LIVEPATCH assignment in either saved config.
Architectural livepatch support is distinct from enabling livepatch. These
symbol counts exclude inlined, indirect, generated and dynamically loaded code.
An exact-name absence alone is not a universal API availability test.

| Package population | Records | With map sections | Generated side-object maps | Side scalar sections |
|---|---:|---:|---:|---:|
| Entry positions | 842 | 186 | 0 | 0 |
| Unique object paths | 786 | 130 | 0 | 0 |

All 842 entry reads succeeded. Duplicate paths have matching packed-object
digests. Defined map symbols in these objects use the operations-table
`__ops_` names; the absence reported here concerns `__side_objects_` maps and
`.data.side.` sections. The default generated `__side_lookup_` function-name
count is also zero. This observation does not exclude arbitrary custom storage,
kernel-owned inode/file state, or maps in other components. It does not change
the existing 800 published / 42 unpublished entry result or the transaction's
36-table count. Entry positions, object paths and table publications have
different denominators.

The source contracts are recorded with ranges and full-file hashes in
`results/source-evidence.json`:

* `object_side.h`'s Native adapter calls the existing livepatch shadow table.
  It requires owner exclusion, drained aliases, a complete free hook, and live
  constructor/destructor code. Its callbacks run under the shadow spinlock.
  This implementation therefore does not supply storage on this configuration
  through its livepatch dependency.
* `object_fields.cpp` provides a separate BPF hash-map service. It uses object
  addresses as keys, flags 0 and pinning 1; on a miss it initializes the
  original pointer and supplied field bits, inserts with BPF_NOEXIST, then reads
  the winning entry. Configured release calls get a delete immediately before
  the original release. The generated deletion calls map_delete_elem; it does
  not invoke a decision/code destructor. The owner still supplies lifetime,
  complete users and safe release. A field initialized to pointer bits is not
  a retained decision.
* `rt_side_maps_prepare` and `rt_side_object_maps_reuse` are wired into existing
  load/reuse paths. Capacity can be explicitly supplied; zero selects the
  existing RAM/original-size calculation. This report does not change that
  calculation, construct a map, or treat map reuse as an object-lifetime proof.
* `side_fields.cpp` handles added scalar fields of mutable static objects.
  That pass is separate from per-request dynamic-object storage.
* `ebpfos_rule_cache` explicitly retains a decision and selected operations.
  Its inherited handoff requires the owner's quiet boundary and exclusion;
  the API is not automatic capture at queue_work. Existing work and timer
  layouts remain those recorded by 2540/2541.
* `ebpfos_task_rule_request/put/enter/leave` belong to the PLT branch. The
  non-PLT implementation of `ebpfos_task_rule_decision` reads the current
  task's binding. Presence of the getter is not a request enter/leave protocol.
* An inode's `ebpfos_operations_owner` retains its selected map after resolve,
  then drops its decision and selection set. This is a valid table-specific
  lease with RCU release, rather than storage for every later I/O request's
  complete composition. Reusing it as the latter would change its contract.
* `ebpfos_rule_bind_view` uses a decision to compose a view, binds current->mm,
  and retains a decision through that mm's binding. `ptview_bind` replaces
  mappings and frees the old binding. Keeping an mm reference alone does not
  make that mm an immutable snapshot of an earlier generation. A sleepable
  worker also needs a valid owner protocol for entering and restoring context.

The frozen source's ext4 path has a per-I/O `io_end` allocation/refcount and
completion release, while a single inode work item drains a list of completed
I/O objects. Queueing under i_completed_io_lock and splicing that list are
distinct boundaries. An inode-allocation-time decision or a single mutable
work-item field is not evidence of each later request's origin; the list may
represent multiple requests. These are source observations, not a new trace
of the upstream candidate or a claim that different compositions actually
co-occurred in one list.

The remaining concrete implementation work is at the request's creation,
handoff and final completion: owned storage, retained originating decision/code,
explicit callback context, and release after all users finish. This report
finishes identifying the existing adapter boundary. It does not implement that
integration or establish object leases, callback composition inheritance,
all-CPU quiescence or physical retirement. The original Native/AOT application
and OOM/partial-export outcomes remain recorded.

The reader's initial summary is preserved. A short postprocessing step derives
the entry/unique-path populations from the saved CSV and extends the initializer
quotation from the unchanged source; it repeats no ELF/image scan. The
invocation file records the initial and delivered reader digests. This is a
standalone observation report, with no new admission or publication condition.
