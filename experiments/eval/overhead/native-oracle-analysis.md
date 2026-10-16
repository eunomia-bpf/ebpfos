# Same-image overhead and separate native-policy controls

Two additional native guests boot the exact retained image used by the
verified cohort. Against these same-image baselines, the ordinary full-cohort
ratios across both policies are BusyBox1.173–1.558x,
accounting1.625–3.016x, round-robin2.966–4.451x and
pipe1.118–1.340x. These are measured mixed workload costs, with
visible variation between guests, not a stable per-call compiler penalty.
The revised policy intentionally changes work; its ratio is a policy outcome.
[Same-image and native-policy matrix](native-oracle-ratios.csv), [jobs](native-oracle-workloads.csv).

The fresh native original/revised pair answers a different question: whether
the same C policy helps without eBPF. In the256-word/snapshot case it reduces
native cost53.8–54.1%; the verified change reduces cost53.5–60.1%.
The revised verified case is1.217/1.098x its revised native-image counterpart,
but this cross-image ratio also includes271 other compiled entries, native
relinking and different allocation/run histories. It is not an isolated
compiler cost. Native pair order reverses; verified copies ran earlier and
same-image native controls later on a shared host. No causal scheduling or
cache explanation is inferred from these durations.

Code inspection finds native original/revised roots151/211bytes,
52/70 instructions and zero calls. Verified roots remain508/720bytes,
171/229 instructions and13/16 read-helper calls; their extents exclude
helpers. The rebuilt original native root differs from the retained image's
150-byte/51-instruction root, so the old native machine bytes cannot stand
in for this oracle. [Code counts](native-oracle-code.csv).
No new isolated per-call span is measured; earlier state-matched spans and
all-entry cost gaps retain their scope. Faster record workloads do not make
the revised predicate itself smaller or faster.
Raw: `results/ev-eval-20261016-17/`. All11 KVM guests use four vCPUs/2GiB
and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0
builds the unchanged C application. Kernel7.1.8 #6 stamps are retained from
the cached build; the two new image hashes distinguish their actual binaries.
The verified arm is partial native Linux with the inherited2,048-subprogram
cap versus upstream256, and unchanged million-instruction limit. No verifier
semantics, budget, JIT or write authority is changed.
