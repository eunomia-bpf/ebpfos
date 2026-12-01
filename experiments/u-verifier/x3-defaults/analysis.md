# X3: default progress and authority scopes

X3 is complete. Source preparation enables E/F by default and uses the existing
protocol selector to emit `loop:kernel_protocol` on source functions containing
lock retry, sequence-counter retry or list walks. Unknown loops remain
ineligible. F keeps the existing default type-level authority rule; an exact
field certificate still wins when it suffices. No executable instruction or
call-path check is added.

Compiler records distinguish enabled defaults from declared assumptions.
Primitive untrusted read contracts now record A at their producer, and an
integer-address ABI replacement retains both scope and default-policy
metadata. The final unit reader combines source and argument records for the
function and its retained callees. A native call without a checked KOperation
or an unknown signature keeps the unit record incomplete.

The upstream verifier names the actual functions that use E and F. These
records are made only when SCC state coverage or widened authority is used.
The result reader decodes those names, keeps the per-function map and adds
uses only from members of the source unit. Generated loader factories do not
contribute. Compiler-declared E/F are not confused with actual use in a
complete admitted record. Selected callee evidence carries its own options;
truncated logs and unmapped names cannot establish a complete record. Known
partial observations do not turn historical missing data into a fully
proven tier.

`make test` passes. Real KVM rejects an untagged retry loop, admits the same
source with its automatically emitted contract and runs native/BPF versions
against the same external producer. Both return 7 after that producer clears
the shared flag. There is no loop cap or timeout in either source loop. The
caller record includes E through its retained callee, while the named use
stays on `wait_flag`. Nine existing F load cases pass, including exact-field
preference and distinct caller/callee authority; task-field writers are never
executed. Focused attribution and contract controls also pass.

Raw results: `results/u-x3-defaults/kvm-caller-profile` and
`results/u-x3-defaults/kvm-F-records`; full test output is
`results/u-x3-defaults/make-test-release.log`. Reusable inputs and the actual
KVM source/config/images are in `/workspaces/u-inputs/x3-defaults`. The KVM
kernel extends the retained X2 source with the recorded X3 patches. The
landed upstream change is `62a79a703fc0dcc4dafaceacfbfab51a7bdcb9f7`; this does not claim execution of
all concurrent workstreams' additional kernel changes. The compiler uses LLVM and
Clang 18.

The first fixture used the wrong mmap length and data offset; its guest
stopped before executing either loop. Array-map mmap exposes value pages,
not the private kernel header. The corrected fixture passes. Earlier full
and focused runs remain in the raw directory. These are focused scope and
execution results, not a whole-Linux admission count or a universal semantic
equivalence proof. The central milestone census owns whole-image gain.
