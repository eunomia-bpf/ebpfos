# Three original bodies execute with actual typed global objects

The focused KVM run in `results/proto-typed-global-contexts-20261014-02/`
admits all three typed callers and independently verifies all three unchanged
Linux definitions. The byte-map arms reject before their definitions are
checked. Processed instruction counts are **48 / 7,972 / 72** for
`ptrace_may_access`, `cputime_adjust` and `swake_up_one`; each log retains the
unchanged **1,000,000** instruction limit. This adds no original-root admission
to U's previously admitted storage group; it adds actual execution evidence.

The compiled guest and separate original-Linux guest each execute **768 calls**.
All nine result words match for every corresponding case. Permission checks
cover two modes on `init_task`; accounting covers the original zero-runtime
filter; wakeup covers an empty initialized expedited queue. Accounting values
are compared relative to that guest's starting snapshot, including both output
values and both stored-field changes. This is not evidence for nonzero-runtime
accounting, contended wakeups, arbitrary object construction or a BusyBox boot.

The BPF image is the existing P image `51a53f1c334484694d3c59ff8f24170b809e752e19b718553118b8e5eee2c9c4`.
Its matching libbpf supplies U's existing source writer tables unchanged.
Native calls use the separate diagnostic kernel with its own configured source
layouts; both images and their exact hashes are in `context.json.gz` and guest
receipts. Both are real KVM runs, four CPUs and 1 GiB each. `report.py` checks
all return codes, admissions/refusals, complete records and the identical Linux
definition bytecode between the two representations. No rejected program runs.

`results/proto-typed-global-contexts-20261014-01/` preserves the initial console
SRCU completion candidate. Its storage was addressable and admitted, but its
list was not initialized: both callers refused the proposed execution. The
native module returned EBUSY; there was no completed three-function
differential. The final fixture uses `rcu_state.expedited_wq`, initialized by
Linux's RCU setup, and still refuses an occupied queue. Early host build fixes
were a discarded caller debug scope, missing UAPI include path and ordinary
module include warnings; none supplies a verifier result.

All raw receipts, objects and narrow IR are compressed under the two cited
results paths. No canonical IR, BTF or image is copied. The execution context
is part of the compiler question: exact BTF representation preserves identity,
while construction and loaded-pointer lifetime remain separate obligations.
