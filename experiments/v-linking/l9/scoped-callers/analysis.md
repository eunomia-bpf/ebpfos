# Keep Native caller ownership through configured Source recovery

Question: can automatic holder recovery distinguish equal static function names
in different compilation units while still recovering every holder of a changed
inline declaration?

Setup: ordinary Clang/LLVM Native objects in a linked executable, a retained
archive with saved Kbuild-style commands, and the existing component reader and
configured Source intake. The focused input has same-named static methods in
separate units, each in its own readonly operations table, sharing a header
inline function. The supplied Source IR initially contains only the first unit.
No entry padding or reservation is added.

The original reader/intake fails with ambiguous configured recipes because the
caller request contains only the Native symbol spelling. The existing archive
resolver already accepts source identities. The reader now retains each Native
copy's actual owner declaration and compilation unit and carries them through
DWARF inline ranges, IR inline locations and optimization-record closure. Caller
intake passes those identities to that same resolver. Distinct request keys can
refer to the same Native symbol without sharing an archive owner. Local methods
continue to exclude unrelated external references.

The intermediate repair exposed a second instance of the same bug: component
private-member edges still joined Native owners by spelling and therefore pulled
in the other unit's method. Those edges now use the recorded owner identities as
well. A direct-method change remains in its unit. Changing the shared header
inline function still requires the other unit and republishes both operations
holders. Missing debug identities retain the existing explicit source-input
obligation; no function receives a compiler, verifier or JIT verdict here.

The execution regression uses retained Linux 7.1.8 LINK inputs, the complete
Native kernel ELF, and the existing modified upstream LLVM 18.1.3 BPF backend.
Configured archive recovery freshly derives the original ext4 file/directory,
Unix stream and fair-scheduler Source components. The existing extractor,
lowering, storage binder, packager and image loader emit and publish them. A
separate fresh image contains the existing original workqueue Source scope and
fixture factory. The retained kernel includes the previously reported Native
relocation-anchor change and committed trusted-context header refresh; it is
not claimed to be a clean-checkout build.

| Control | Result | Raw evidence |
|---|---|---|
| Original reader and caller intake, equal static method names | Ambiguous configured source recipes | `results/autobind-l9/scoped-callers-intake/before-unit.log` |
| Scoped recovery before the private-edge repair | Direct-method change incorrectly includes the other unit | `results/autobind-l9/scoped-callers-intake/after-unit.log` |
| Corrected direct-method and shared-inline changes | Pass; local method stays local, changed inline member reaches both holders | `results/autobind-l9/scoped-callers-intake/final-unit.log` |
| Archive selection, local/external users, weak definitions, packaging | Pass | Same unit log |
| Ordinary inlining-record propagation | Pass | `results/autobind-l9/scoped-callers-intake/inline-unit.log` |
| Fresh original Source ext4, socket and scheduler transaction | Pass with namespace/cgroup Native peer, shared objects/text and rollback | `results/autobind-l9/scoped-callers-dispatch-kvm/source_dispatch` |
| Fresh original Source work constructor and worker callback | Pass with namespace/cgroup Native peer and rollback | `results/autobind-l9/scoped-callers-work-kvm/linux_work_view` |

An initial broader inline-test command also selected an inherited entry-reserver
control without supplying that tool and failed on its missing environment
variable. Its raw log is retained. The focused ordinary-inline run excludes
that reservation-only control; the inherited reservation work remains set aside.
The ordinary verifier's actual contract failures remain in the image receipts;
the emitted functions run in the trusted tier. These guests do not establish
static admission.

Limits: the real workqueue regression retains the earlier fixture-factory outer
binding and synchronous constructor. It does not execute the complete configured
ACPI caller graph, reused or preinitialized work, or prove callback origin and
reclamation for every deferred holder. The same-name collision is exercised by
focused frontend/partitioning controls; the KVM guests exercise real Source paths
through the resulting shared pipeline. No coverage, census, performance,
instruction-parity measurement or full-suite result is claimed. Complete L9
binding, mutable holders and deferred lifetimes remain open before L5.

Conclusion: automatic Source recovery and component membership now preserve
Native owner units rather than conflating equal static spellings. The generic
rule fixes both observed failures while retaining shared-inline holder recovery.
The change runs only during discovery and compilation preparation; it adds no
ordinary call-path instruction, padding, owner interface or dispatcher.
