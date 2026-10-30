# Prepare original bindings from an active view

Question: can the linker prepare another component while its calling process
already has a selected kernel mapping?

Setup: reuse the existing source-compiled nested union holder and NULL Native
callback fields. The normal image and component paths load verified methods,
select them on an existing handle and retain the original table address.
While the component view is active, the same control prepares a fresh graph
through the same component API. Inputs, compiler, matched Linux kernel and
BTF encoders are in `config.json`.

The baseline fails the later component load. Both the initial table copy and
original callback reads used the caller's current mappings. Under a selected
view those reads saw JIT pointers, which are not the original Native callbacks.
The publisher therefore rejected its own selected replacements as Native source.

The existing mapping module now provides a cold original-kernel read. It uses
Linux's temporary-mm support, disables scheduling and interrupts only around
the no-fault copy, and restores the prior context before returning. Buffers
are allocated before that section. Table preparation and original callback
reads use this shared operation. There is no new dispatch, callback capture,
owner handoff, wrapper or check on ordinary method calls.

| Control | Result |
|---|---|
| Earlier publisher prepares within an active view | Reproduced component-load failure |
| Initial preparation from the Native view | Verified methods |
| Fresh graph prepared while the first view is selected | Verified methods; distinct program identities |
| Existing view after preparation | Correct selected behavior |
| Faulted original-kernel read | Error returned; selected behavior preserved |
| Original table address | Preserved |
| Detach | Native NULL state restored |
| Invalid bindings and metadata | No publication or workload execution |
| Module release | Pass |
| Focused component and BTF units | Pass |

The first retest used an old fixture after its rebuild failed on a stale
module export list. It reached successful nested preparation but could not
validate the new fault control. That failed run is retained. Running the
ordinary kernel modules build regenerated the real export list; the matched
fixture and final KVM run then passed, including a genuine no-fault read error
and the following selected-view observation. Final raw output is under
`results/autobind-l9/active-prepare-final-kvm/`.

Limits: the fresh graph is prepared and released, not published over the active
rule. This is a scalar immutable-table fixture. It does not establish writable
object selection, whole-image completeness or the full real-path acceptance.
The synchronous mapping backend remains uncommitted while deferred-origin
inheritance fails. No submitting-view capture was added. Complete graph
reclamation and L5 remain later work; existing retention checks stay.

Conclusion: preparation now reads original Native bindings independently of
an already selected view, and restores that view after both successful and
faulted copies. Ordinary linked method dispatch is unchanged.
