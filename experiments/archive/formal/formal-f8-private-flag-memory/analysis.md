# Typed source helpers preserve private saved-flag storage

Question: can source helpers save and restore flags through an automatic
integer's address without assuming that arbitrary pointer arguments are
private, unaliased or unchanged?

The baseline rejects a direct write-helper/read-helper restore with
`return obligations differ`. The focused `before.log` retains that failure.
Earlier scalar facts deliberately exclude address-taken locals; pointer-bit
stability alone cannot justify retaining their contents.

Setup: [config.json](config.json) records Clang/LLVM 18, rebuilt existing
source and summary tools, retained Linux 7.1.8 KVM image and reusable inputs.
The existing source flags fixture supplies typed word helpers, stable local
pointer forwarding, nested saves, aliased arguments and unrelated Native lock
calls. Negative controls include opaque calls, returned pointers, generic
selection, partial-width and incompatible scalar types, and volatile views.
Native effects and faithful source/code-generation correspondence remain
premises. The incompatible-type control is a compiler-warning diagnostic;
none of these source bodies executes in the guest test.

The existing source reader records integer pointee types, qualifiers and
address domains, and distinguishes address-taken scalar candidates from
otherwise unsafe variables. The existing summary analysis closes a typed
pointer-use footprint over available source calls. Direct scalar accesses
and proved forwarding retain it; publication, opaque calls, incompatible
accesses and unsupported pointer expressions revoke it. Unknown syntax is
not evidence of no capture. Stable local pointer aliases reuse the existing
parameter/local binder and builtin address round trips.

A mutable automatic integer retains facts only when its address uses meet
that footprint. A composed helper's memory parameter then names the actual
private source object, with matching canonical scalar type, precision,
storage width and address domain. Aliased parameters name the same object.
Callee-local/result initialization clears private analysis temporaries while
preserving the borrowed caller storage. Source stores update that object;
subsequent reads copy its current value at their actual source points.

Bare memory parameters carry no private-storage premise: their contents
remain unknown, including after a write. Only a source call bound to proved
private storage can retain these memory facts. Integer values remain separate
from resource ownership, verifier permissions and memory-bound contracts.
The existing context checker and executable code are unchanged.

| Focused check | Result |
| --- | --- |
| Baseline direct pointer-helper restore | Rejected; missing private-storage relation reproduced |
| Direct save/read helpers on an automatic integer | Accepted; original IRQ state restored |
| Stable local alias and source forwarding | Accepted |
| Nested saved objects | Accepted; values remain independent |
| Two helper parameters bound to the same object | Accepted without clearing the caller's value |
| Unrelated Native lock calls between save and restore | Accepted under the existing Native-effect premises |
| Available source helper writes zero | Established write replaces saved IF; output remains IRQ-off |
| Opaque pointer use or returned pointer | Relation unknown; restore rejected |
| Generic selection hiding a returned pointer | Relation unknown; restore rejected |
| Partial-width or same-size incompatible scalar view | Relation unknown; restore rejected |
| Volatile view | No private scalar fact; restore rejected |
| Bare read/restore helper entered IRQ-off | No memory relation assumed; rejected |
| Bare read/restore helper entered IRQ-on | Accepted; both branches remain IRQ-on |
| Existing source/context, scalar, compound, alias, blocking and IRQ controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated contracts in real KVM | Pass |

[Results](results.csv) links final checks and raw output. The earlier
`escaped_restore` fixture passes a pointer to an available helper that writes
zero without capture. Its code is unchanged. That write is now established,
so the focused control checks the IRQ-off output rather than retaining the
old unknown-relation rejection. Opaque and actually escaping uses still
retain their rejection. An intermediate build diagnostic and the old expected
verdict remain in raw logs; final evidence uses the footprint builds and
final unit/KVM runs.

Limits: KVM executes the unchanged C metadata checker on generated valid and
rejected contracts, not source/BPF bodies or physical flags/IRQ operations.
Source/MC/CFG, pointer-use coverage, private object identity, typed memory
and value transfer, Native effects and code-generation correspondence remain
premises. Existing Lean models build without a new end-to-end pointer/value
correspondence theorem. The rule covers proved private automatic scalar
storage and typed source forwarding; global/heap memory, unsupported casts,
more complex aliases, const or volatile storage and unbound memory arguments
remain conservative. It establishes neither bounds nor reference/token
ownership or lifetime. Complete F8 and whole-image admission remain open.
Pointer-footprint closure and expanded graphs have unmeasured whole-image
cost. No verifier, kernel, runtime checker, tier or ordinary call path changes.
MEASURE owns coverage and program-context parity; the coordinator owns the
full suite.

Conclusion: one typed source footprint rule now lets supported helper calls
retain private saved-flag storage. Actual source writes and aliases affect
that value; missing capture or type facts do not manufacture a relation.
