# Existing 272 entries across the refusal workload

All 272 entries from the frozen cohort are installed in each compiled guest.
The counted pair observes 48 compiled entries during retained-record batches,
including 45 members of the fixed 1,012-function canonical BusyBox trace.
Native counts and each compiled version are reported separately. Installed
entries, observed calls and canonical trace membership remain distinct.
[Entry counts](refusal-entries.csv), [module counts](refusal-modules.csv),
[all positive batch counts](refusal-calls.csv), [observer misses](refusal-misses.csv).
The trace denominator is historical workload coverage, not a full-subsystem
execution denominator. This run adds no new compiled functions.

Two additional batches in each guest run before any healthy publication
following the selected refusal points. The counted compiled guest records
32,768 calls to the still-active memory predicate in each batch and zero to
the inactive version. Native controls observe their native predicate instead.
[Post-refusal calls](refusal-survivor-calls.csv). All 816 fentry attachments in
the counted native/compiled pair succeed and all report zero recursion misses.
The counting window covers the batch, control transfers, validation and
background activity, not
only the inner update loop. Zero observed calls do not establish that a body
is unreachable. Plain guests contain no removable entry counters.

This validates continued execution of ordinary `mm/vma.c` code with the
existing cohort. It does not establish execution of every source body,
a complete scheduler/VFS module, or broader driver coverage.

Raw: `results/ev-eval-20261016-19/`. Six serial KVM guests use the same
retained Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs/2 GiB and actual
TSC readbacks. The controller is rebuilt from frozen EV16 runtime sources,
changing only the evaluation protocol; all 272 compiled bodies, manager,
counters and the C record worker are retained executed inputs. The original
and revised memory bodies are the complete-source EV16 outputs. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No verifier semantics, JIT, budget or authority change. This remains partial
native Linux, not a whole compiled subsystem or eBPF kernel.
