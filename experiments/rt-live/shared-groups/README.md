# Shared immutable group-list component

This fixture uses the shared `tools/rt.py source` and `tools/rt.py run` commands.
The accepted baseline is unmodified `kernel/groups.c`, selected by name through
the configured Kbuild recipe; `scalar.c` is an earlier prototype. `pairs.c`
gathers two converted IDs into one native little-endian64-bit user write, with
an odd scalar tail and ordered scalar retry on pair faults. `batched.c` records the earlier stack-buffer experiment;
its native bounds/stack-identity/verifier limits are not bypassed. The intentionally
incompatible source writes `group_info.ngroups`, violating the original read-only
capability. Its actual current-image admission refuses before selection.

The launch prefix initializes one257-element Linux group list before both
controllers fork. Each exec child becomes its own process group. The removable
observer's tags are1=group_info,2=cred,3=user_namespace. Equal nonzero tag1
identities from both selected workers establish a shared kernel object, rather
than just equal group values. Each session uses one implementation at the actual
getgroups syscall entry; applications use ordinary syscall callers.

Compatibility obligations for this cut:

| Obligation | Check | Limitation |
|---|---|---|
| Representation | Native/compiled BTF entry checks; unchanged kernel group/credential layouts;32-bit native GIDs and explicit little-endian pair encoding | No layout migration is attempted |
| Field invariants | No direct native field-write authority in either good version; incompatible count store must fail actual verification; every returned ID/count checked | Native constructors supply group-list validity; bounded execution is not a general equivalence proof |
| Synchronization/lock order | Shared group list is immutable; both versions only read it; native user-access primitives retain their original contracts | No pair of competing kernel-state writers is demonstrated |
| Ownership/lifetimes | Normal fork/credential references retain group_info; native copy primitives only write the caller's output; both identities observed | User output arrays in this fixture are separate |
| Callbacks/in-flight work | Only synchronous compiled calls/helpers; source code leases retained through drained exec children; peer version stays active | No worker/IRQ version routing is established |
| Migration/rollback | Layout unchanged; incomplete candidate is refused without changing selection; unlink and rollback re-run exact outputs | Code rollback does not undo already committed user copies |

Timing samples are whole ordinary getgroups syscall calls, include clock-read
cost, and must come from a separate observer-free native/compiled pair. They
are not the isolated cost of version binding. The observed pair establishes
routing/object sharing; its durations receive no probe-free cost credit.

The final two matched KVM pairs pass16 bytewise comparisons and352 worker checks,
with3,324 observed compiled calls on one shared group_info object. The original
pair-copy prototype failed the added odd fault-prefix test; both its raw failure
and the corrected rerun are preserved. This is a bounded immutable-state case;
full acceptance PoC6, mutable-writer compatibility and complete pipe/allocation
replacement remain open. [Analysis and CSVs](../distinct-components-20261018-01-analysis.md).

Extract the final evidence (no guest runner is duplicated here):

```sh
python3 experiments/rt-live/shared-groups/analyze.py \
  --raw results/rt-distinct-components-20261018-01 \
  --out experiments/rt-live/distinct-components-20261018-01-data/groups
```
