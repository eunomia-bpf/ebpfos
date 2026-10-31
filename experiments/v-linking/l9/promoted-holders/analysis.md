# Preserve private holders after LLVM promotion

Question: do automatically derived holders and table bindings keep their
original source identities when LLVM extraction promotes internal definitions
to external IR linkage?

Setup: LLVM 18 `llvm-extract --rfunc=.* --rglob=.*` operates on the existing
linked Source input, preserving its bodies and source-local debug records.
Focused host inputs use separate C units, shared header definitions, stock
Native fentry metadata, and Native DWARF with and without file checksums.
The previous reader puts another represented unit's private body into each
promoted header holder. Fixing function ownership alone exposes the table
case: promoted tables lose their Native storage coordinates and retain a
compiler-local name that the live loader cannot resolve.

The existing reader now recognizes retained source-local debug identity as
well as internal LLVM linkage. It uses the existing configured-unit join for
functions and the existing source-static resolver for tables. It does not add
an analyzer, new binding inventory, compilation refusal or execution tier.
Missing-unit intake and actual inline copies keep their existing behavior.

The execution control reuses the existing ambiguous-header module and
controller, the shared component compiler, modified upstream LLVM BPF backend,
and matched image loader. Only the discovery input and its compiled holder
objects change. The unchanged retained Linux 7.1.8 #61 guest uses Ubuntu
Clang/LLD 18.1.3, a 2 GiB KVM guest, PCID/LA57 disabled, and the existing
`pti=off mitigations=off` setup. This is a matched prepared kernel, not a
clean-current-HEAD build. The reader uses the retained entry-metadata header
to exclude inherited uncommitted reservation work.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader, extracted shared-header definitions | Fails independent-holder assertion | `results/autobind-l9/promoted-holders/before-unit.log` |
| Function-only correction, extracted static tables | Fails Native symbol/coordinate assertions | `before-table-unit.log` |
| Function-only KVM input | Loader returns ENOENT before publication; Native results remain | `kvm/ambiguous_holders/run/controller.stderr.gz` |
| Complete reader correction, discovery and storage controls | Pass, including existing inline and missing-unit intake | `final-unit.log` |
| Extracted holder image in KVM | Actual callback loads are verified; original table locations return 337 and 3337 | `kvm-storage/ambiguous_holders/run/controller.stdout.gz` and `section-image.json.gz` |
| Native baseline, rollback and module release | Pass | Same guest's `checks.csv.gz`, `section-image-checks.csv.gz`, `rmmod.rc.gz` |

No NOP padding, reserved entry, owner adoption, wrapper or call-path check is
added. Publication uses the existing per-view data mapping and rollback.
The failing input is retained separately from the corrected prepared image.

Limits: this rule uses source-local debug metadata that survives promotion;
it cannot reconstruct identities after that metadata is removed. The read-only
discovery ELF omits only the module marker, as in the preceding ambiguity
control; the actual guest module is unchanged. Core-style discovery therefore
does not establish Core-private execution. These module controls do not solve
queued-operation inheritance, mutable-holder coherence, Native escaped-code
retirement, or complete ext4/socket/scheduler/workqueue/container acceptance.
No whole-kernel instruction-parity, performance or coverage result is claimed.

Conclusion: promotion no longer changes which configured function instance a
holder contains or which Native table allocation it binds. Focused host and
real KVM tests establish this reader fix; complete L9 remains in progress.
