# Selected source containers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain a validated enclosing record on the selected pointer while checking every incoming write span | Pending WK; one scoped data span recovered in a CORE scheduler body | Two actual bodies LLVM-verified with identical instructions; existing static/indirect compiler suites pass; no KVM |

`__dequeue_entity` has **19 → 18** unresolved store spans; `dequeue_entities`
stays **11 → 11**. Both canonical and WK `145603` prepared inputs give the
same pair over 70 stores. The source container covers the selected write;
it supplies no fact about unrelated uses of the incoming pointers. Incoming
callback overlays, smaller parents, NULL/unknown inputs, erased code,
undominated declarations and overruns still refuse. No pointer or call type
changes. The earlier guarded-NULL candidate matches no store and is withheld.

These CORE writers reach **14,346 / 14,345** overlapping roots in the saved
`132432` graph. Latest completed WK `115921` still ranks APIC read/write at
**12,208 / 12,207** blocked compiled roots and clock read at **12,203**;
no SC-owned admission loss is reported. Unknown updates, other writers and
unread source bodies keep those target sets open. WK's next containing full
run owns the admission and closure delta.

[Key CSV](selected-containers-20261011.csv). Raw frozen C++ sources, paired
queries, identities and compiler controls: `results/sc-core-null-inputs-20261011/`,
compressed after publication to `results/sc-core-null-inputs-20261011.tar.gz`.
The first candidate resolves zero spans; a misplaced edit fails to build.
The first boundary control misconstructs its BTF records; another assertion
mistakes an existing scalar field identity for a callback identity. Corrected
controls pass. The [BTF append lesson](../../archive/lessons/btf-builder-appends-last-record.md)
retains a direct API reproduction. Canonical IR/BTF and WK inputs are read
in place; no image batch or execution fixture was launched.
