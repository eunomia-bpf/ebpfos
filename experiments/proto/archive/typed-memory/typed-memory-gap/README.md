# Typed-pointer model gap: read and write controls

**Zero newly admitted WK failures; differential execution untested.** U's
experimental typed-context/field-authority hooks were probed in four-CPU KVM.
The image is **not canonical stock Linux**. These are load-only diagnostics;
no candidate program executed. U owns the model decision.

| Rule / source control | Functions newly admitted | Differential test |
|---|---|---|
| Typed chain reads: `device_is_bound` (2/2 loads), `task_prio` (3/3) | 0; both already admitted by WK | Not executed |
| Pointer store: `__bpf_lru_node_move_to_free` (0/1) | 0; writer rejects | Not executed |

All six ELF wrappers report program BTF `EINVAL`, then libbpf ignores optional
BTF. Reads use static subprograms in caller context; trusted/untrusted labels
therefore do not test distinct global argument contracts or independent named
root admission. The writer rejects at instruction 8 with
`memory control: writable function or pointer trust unavailable`: eight field
entries do not supply usable function ownership. Its chain read produces an
untrusted `list_head` pointer. Wider admission coverage remains unmeasured.

Calibration controls supply small valid BTF directly:

| Store/control | Load result |
|---|---|
| declared `list_head.prev` pointer store | admitted |
| no authority table / permission for `next` instead | rejected: field missing |
| **scalar 7 stored into `list_head.prev`** | **admitted, never executed** |
| `current_task` per-CPU slot dereference | rejected: `invalid mem access 'scalar'` |

**Open safety gap:** destination-field permission does not establish stored-value
pointer type, lifetime or authority. The hook lacks stored-value/current-function
context. This is diagnostic evidence against the candidate, with no product
admission credit or reason to loosen stock semantics.

[Raw final run](../../../../../results/proto-typed-memory-gap-sysfs-20261010): compressed
serial, all calibration logs in `guest-output.tar.gz`, WK baseline, rows, sources
and experimental image SHA in `command.json.gz`.
[Full record and command](../../../../../archive/history/2026-10-10-proto-typed-memory-gap-rounds.md)
retain stale-image/rebuild/sysfs attempts, context extents and BTF IDs.
[Condensation evidence](../../../../../results/docs-cleanup-typed-memory-gap-20261010.tar.gz)
retains the original snapshot. The
[stored-value lesson](../../../../../archive/lessons/px2-field-authority-value-type.md) and
[optional-BTF lesson](../../../../../archive/lessons/px2-optional-program-btf.md) document
these traps. The prototype reuses U's setup; no competing model is implemented.
