# Native variable identity survives duplicate names

Question: can Native BTF variables with the same name select their own
operations storage, instead of silently changing the first matching object?

Setup: `config.json` records the matched Linux guest, compiler, Source callback,
Native fixture and prepared inputs. Linux's kprobe and uprobe profilers have
separate readonly `profile_seq_op` objects with the same record type and symbol
name. Their Native BTF retains distinct variable IDs and section offsets. The
existing controller registers real probe events, with the uprobe backed by a
file on ext4, then reads the actual tracing profiler files. A Source diagnostic
callback returns an error without reading any argument. It compiles through the
shared component pipeline, loads verified through the existing field-prototype
path, and uses the existing cold Native register-prefix contract for ignored
arguments. It is not a Linux-source profiler admission.

The previous storage resolver discarded the variable ID and used the first
same-named Core symbol. Both BTF descriptors therefore changed the same
profiler. Publication, execution and rollback all succeeded individually;
checking that both distinct variables could select distinct files exposed the
wrong-object binding.

The existing operations allocator now resolves the actual Native BTF variable
through its data-section record. An unambiguous resident variable in that same
section provides the relocated base; the requested variable's retained offset
identifies its storage. Existing Native storage bounds remain shared by symbol
and section-derived lookup. Section names do not form an interface allowlist.
The existing Core symbol collector now also serves data lookup, preserving
function-text selection and distinguishing a real zero-valued match from no
match. Multiple names or symbol records at the same address remain compatible;
different same-named addresses cannot become a legacy first-match binding.
Providers without section records retain unique-symbol lookup. The existing
Native provider/module lease rule remains in force.

| Control | Result |
|---|---|
| Previous kernel, verified callback and distinct Native variable IDs | Both selections incorrectly affect the same profiler |
| Each variable with section-derived storage | Selects its corresponding profiler independently |
| Actual kprobe and uprobe profiler reads | Execute the selected verified callback |
| Independent group | Both profilers remain Native |
| Detach after each selection | Both profiler files return to Native behavior |
| Existing inherited Core and module storage views | Pass |
| Existing module identities, ABI and target-lease controls | Pass |
| Actual resolver with real BTF and mocked Native symbols | Duplicate names, arbitrary section name, aliases, zero-valued collision, bounds and missing anchors pass |
| Existing Native function and BTF field controls | Pass |

The baseline is `results/autobind-l9/storage-identity-baseline-kvm/`.
Final execution and regressions are in
`results/autobind-l9/storage-identity-final-kvm/`. Raw output records each
variable selection and the actual read outcomes. The same Source callback is
verified in both kernels; this is a binding fix rather than an admission gain.
No Native entry, NOP reservation, wrapper, owner handoff, runtime capture or
ordinary call-path instruction is added. All new mechanism work is cold map
preparation and symbol resolution.

Initial setup logs are retained: the first loader probe lacked a field context
because the Native static callbacks have no callable FUNC record in this
prepared BTF. Adding the existing operations marker and field-prototype context
loads the same Source body correctly. An initial kernel build used an
unavailable convenience predicate for the data-section kind; the normal BTF
kind test corrects that build error. Neither failure is hidden as a Native
fallback or final execution result.

Limits: this fixes Native storage identity for the variable IDs supplied to the
kernel operations API. Existing Source-image table manifests still use names;
carrying the discovered Native variable identity through duplicate-name image
publication remains open. A provider needs usable section metadata and a
resident anchor, or an unambiguous legacy symbol. Mutable-field rebinding,
preinitialized deferred-origin inheritance, complete Source ext4/socket/
scheduler/workqueue acceptance and eventual callback-graph reclamation remain
open. Existing paging restrictions remain. Host symbol mocks are cold
resolution controls, not execution evidence. No full `make test`, census,
coverage or performance experiment was run.

Conclusion: Native BTF section offsets can distinguish same-named operations
objects without owner cooperation or new call-path work. The tested variables
now bind their actual storage and roll back independently. L9 remains in
progress before L5.
