# Measured property lookup

Compressed `results/proto-property-entry-20261013-01/` retains the canonical
source leaf and real comparison helper, unchanged generic split, generated
native/BPF objects, complete named verifier logs and separate KVM commands
and serial output. The preflight directory retains its one recursive source
extraction. Canonical IR, BTF and the image stay in place. First builds and
both guests pass. The actual compiler/image identity is in the README;
this diagnostic guest differs from WK's `084455Z` verifier image.

The native guest runs original source and an observation clone on 138
immutable field images. Both match a separate first-match fixture model.
The BPF guest checks both accepted forms against every native read prefix,
the final trace, full input bytes and exact returned pointer. All 276
comparisons preserve 218,978 reads, zero errors. Native traces independently
count non-sentinel property advances and equal nonzero byte continuations;
1,500/52,319 counts exactly match the single-step phases. Grouped pending
counts equal each request's total taken edges divided by sixteen.

The fixture uses the actual 32-byte property layout, with its name pointer
at offset zero. An empty name is a valid string; a NULL name ends the array.
A matching entry after an early sentinel must remain unread. Distinct value,
length and type fields do not participate in this source lookup. Positive
returns leave later entries unread. Input images remain immutable; live
property mutation, writer ordering and lifetime are untested.

The uncut observer retains both loops and rejects after 117 processed
instructions. Step/group get independent named successes at 314/377, with
231/294 BPF slots and 1,241/1,526 JIT bytes. The unchanged full-width record
needs 200 bytes and nineteen spills. Its array edge saves the name read that
precedes the backedge; its string edge keeps the current property while the
comparison continues. Complete and invalid re-entry change neither record
nor input. No source cap truncates an array or string.

This measures generic control-flow splitting on the original lookup logic.
Private encoded pointers and checked source readers leave live type authority,
lifetime and compiled runtime re-entry open. No product change, new low-level
operation, native-set addition, whole-image count or BusyBox execution is
claimed. The [native-set plan](../../../../../docs/native-set.md) stays unchanged.
