# One-entry publication under the memory and BusyBox workload

Four compiled guests make 48 loaded requests: four initial native-to-compiled
publications and 44 compiled-body retargets. Ordinary retarget medians are
6.73/7.54 ms; observed copies are reported separately. These are complete
userspace control-request durations, including transport and publication,
not just the machine entry update. Verification/loading occurs earlier and
is retained separately. [Request summary](current-state-summary.csv),
[all requests](current-state-requests.csv), [loads](current-state-loads.csv).

A BusyBox loop and periodic userspace heartbeat run while these requests are
made. [Heartbeat intervals](current-state-disruption.csv) retain overlapping
and non-overlapping windows, including maxima. Association with a request is
not a causal bound on disruption, and a heartbeat does not detect every
interrupted kernel operation. All fixed jobs finish after version selection;
this run does not hold one application transaction across publication.
Earlier retained-record-process continuity keeps its separate scope.

Native code is restored before close and entry-byte comparisons match.
Graphs remain retained: no frame-drain time, physical retirement or general
state inverse is established. Scaling results for 272 entries remain separate.

Raw: `results/ev-eval-20261016-18/`. Eight serial KVM guests use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0 builds the C workload. The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged. This is partial native Linux with one compiled memory entry, not a whole eBPF kernel. No verifier semantics, budget, JIT or write authority changes.
