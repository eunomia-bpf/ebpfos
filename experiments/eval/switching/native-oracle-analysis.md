# Verified updates with a separate native algorithm control

The three verified guests issue36 loaded requests under concurrent BusyBox:
three initial native→compiled publications and33 compiled-version changes.
Ordinary retarget medians are38.39ms / 54.39ms, excluding first publication.
[Request breakdown](native-oracle-summary.csv), [all requests](native-oracle-requests.csv),
[loads](native-oracle-loads.csv), [heartbeat windows](native-oracle-disruption.csv).
Load duration includes object preparation, verification/JIT and transport;
retarget duration includes the userspace request and publication. Neither is
an isolated instruction or verification-only cost.

Each protected-record job starts after selecting its version and exits before
the next selection. These jobs do not establish continuity inside a live
transaction. BusyBox and the userspace heartbeat do overlap loaded updates;
no lost record work is inferred from a between-jobs test. The earlier EV16
retained-process experiment supplies the separate continuity evidence.

The native oracle images have a fixed policy from boot and execute no update
requests. Their workload costs do not measure native hot-update latency.
Old verified graphs remain allocated; arbitrary kernel-frame drain, physical
retirement and state migration remain open.
Raw: `results/ev-eval-20261016-17/`. All11 KVM guests use four vCPUs/2GiB
and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0
builds the unchanged C application. Kernel7.1.8 #6 stamps are retained from
the cached build; the two new image hashes distinguish their actual binaries.
The verified arm is partial native Linux with the inherited2,048-subprogram
cap versus upstream256, and unchanged million-instruction limit. No verifier
semantics, budget, JIT or write authority is changed.
