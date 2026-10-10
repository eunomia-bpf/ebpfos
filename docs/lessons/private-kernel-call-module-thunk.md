# A private native call referenced an unavailable module thunk

The first build of the [nofault store prototype](../../experiments/proto/nofault-store-prefix/README.md)
attempted a private call to unexported `copy_to_kernel_nofault`, with temporary
kprobe address discovery and a non-ENDBR indirect-call declaration. Module
modpost failed on `__x86_indirect_thunk_nt_rax`, which this configured image's
`Module.symvers` does not export. It exports the ordinary
`__x86_indirect_thunk_rax`. No module loaded, no probe registered and no KVM
execution occurred in that attempt. Matching GCC 13.3 to the image did not
make this private call site linkable.

## Cause, options and decision

The generated call site's thunk dependency was outside the image's exported
module interface. The recorded failure establishes the missing symbol, not
which compiler or objtool transformation chose it, and not an IBT runtime
failure. Address discovery alone cannot supply a linkable native call ABI.
Adding an export or changing mitigation settings would enlarge this test
kernel's interface merely to study store effects.

The successful control instead compiled the small C store body locally using
Linux's existing exception-table macros. This avoided the private call while
retaining the store sequence being studied, at the cost of narrowing the
claim: it measures the local source body, not execution of the core function.
No kernel export, mitigation setting or product code was changed. Other
private-call prototypes must assess their own actual module dependencies.

## Evidence and rule location

`results/px3-nofault-store-prefix-20261010-01/` retains commands and compressed
host build failure. `results/px3-nofault-store-prefix-20261010-02/` retains the
successful KVM control's build and instruction evidence. The prototype README
analyzes both, and its neighboring [CSV](../../experiments/proto/nofault-store-prefix/measurements.csv)
includes the explicit modpost failure row as well as measured guest results.
[AGENTS.md](../../AGENTS.md) owns truthful execution scope;
[Design P1/P4](../design.md) owns product architecture and source semantics.
This is a native test-carrier fact, not a new product bootstrap mechanism.

Notice this before launching a guest: complete the actual module link and
inspect the emitted relocation's availability in the configured image's
export table. A usable target address and a matching compiler version do not
establish that the generated module call can be linked.
