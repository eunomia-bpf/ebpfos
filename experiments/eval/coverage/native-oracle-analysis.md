# Call coverage for the native-policy comparison

The verified counted guest installs the same272 entries and observes
57 during protected-record job windows;54 belong to the
canonical1,012-function BusyBox trace. Twenty-eight observed entries are in
kernel/sched and three in mm. These windows include process launch/wait,
fork/exit, control work and background guest activity, not per-task call stacks.
[Entries](native-oracle-entries.csv), [modules](native-oracle-modules.csv).

The memory predicate counts786,440 calls per verified version. Separate
native original/revised images each count1,572,880 calls at that function's
real entry. Native observers deliberately select only this one function;
blank native columns elsewhere mean unmeasured. All546 fentry attachments
succeed and report zero recursion misses. [Job deltas](native-oracle-calls.csv),
[observers](native-oracle-misses.csv). Ordinary timings exclude these counters.

Fifty definitions per complete mm/vma.c input do not establish50 verified
bodies: only one newly compiled memory predicate supplies the comparison.
Installed entries include retained forwarding/instrumentation implementations.
The prior88 full-workload and47 retained-batch counts have different windows;
this57-entry result is not a compiler admission gain. Full-subsystem execution
and all-entry costs remain open.
Raw: `results/ev-eval-20261016-17/`. All11 KVM guests use four vCPUs/2GiB
and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0
builds the unchanged C application. Kernel7.1.8 #6 stamps are retained from
the cached build; the two new image hashes distinguish their actual binaries.
The verified arm is partial native Linux with the inherited2,048-subprogram
cap versus upstream256, and unchanged million-instruction limit. No verifier
semantics, budget, JIT or write authority is changed.
