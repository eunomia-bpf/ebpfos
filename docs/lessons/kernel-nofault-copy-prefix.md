# A matching nofault status can hide erased destination writes

The [partial kernel nofault copy prototype](../../experiments/proto/nofault-copy-prefix/README.md)
ran 4,800 native `copy_from_kernel_nofault` and 4,800 compiled helper calls
in KVM. Both returned EFAULT on 3,008 calls and preserved inherited
page-fault-disable counts 0/2, IRQ state, preemption count and RCU depth at
measured native boundaries. Nevertheless their buffers differed on every
failed copy. On 1,472 failed calls the native destination retained completed
loads, totaling 16,768 source bytes that `bpf_probe_read_kernel` cleared.
The control included 2,400 actual hard timer callbacks; successful copies
and writes beyond the requested length matched in both contexts.

In this x86 image, `kernel/mm/maccess.c` processes 8-byte loads, then 4/2/1
for the tail. A 15-byte request with 12 readable bytes retained 12 source
bytes. A 24-byte request with 12 readable retained eight and wrote that same
word again at the failing load's destination. Thus readable bytes, completed
copy bytes and changed destination bytes are different quantities. The
faulting word's contents are image observations; the control validates the
completed prefix and records the rest without guessing a portable failure
value. This extends [the failed-destination lesson](nofault-copy-error-destination.md).

`bpf_probe_read_kernel_common` in `kernel/include/linux/bpf.h` explicitly
zeros the whole requested destination on a negative native copy return.
Comparing status alone would miss that loss of earlier writes. For a source
that observes those writes, faithful compilation needs the source load/store
sequence and exception continuations, rather than a bulk substitution based
on a common error code. This is a semantics result, with no product lowering,
verifier change or WK admission claim.

Raw: `results/px3-nofault-copy-prefix-20261010-01/`. The prototype README
analyzes the run and its neighboring committed CSV contains counts, verdicts,
context observations and full destination snapshots. Compressed logs retain
the actual image's native-copy and admitted compiled instruction evidence.
