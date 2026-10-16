# The same policy also benefits a native Linux build

The native changed-policy comparison is now executed. Original/revised native
images consume the exact complete mm/vma.c frontend outputs used by EV16's
verified replacements. The frozen Linux recipe relinks1,046 cached objects,
rebuilds common registration objects and uses ordinary native LTO, objtool,
BTF and boot-image tools. This is not an eBPF whole-image batch.
[Builds](native-oracle-build.csv), [native-image recipe](../native_policy_build.py).

The existing agent proposal changes ordinary is_mergeable_anon_vma, which has
no extension hook. It defers populated shared merges only for mm_users==1,
0<=map_count<128 and more than16 available mapping slots. It adds no stores.
The native images keep each policy fixed from boot. Verified guests switch
between the same C-derived policies at the original entry among272 installed
functions; the other271 objects and runtime are frozen from EV16.

The heaviest case updates256 words/transaction and takes16 fork/COW snapshots
per16,384 transactions. Complete allocation-lifetime medians, in ns/transaction:

|Pair|Native original→revised|Verified original→revised|
|---|---:|---:|
|1|2532→1170|3569→1423|
|2|2554→1173|2770→1288|

This is53.8–54.1% lower native cost and53.5–60.1% lower verified cost.
Each native median has8 samples and each verified median4. All12 ordinary
case comparisons are retained, including lighter/no-snapshot controls.
[All medians](native-oracle-benefit.csv), [all528 cases](native-oracle-samples.csv).
Both native and verified revisions retain5 arena VMAs versus3 originally,
including guards; every case releases all mappings. Benefit and retained
fragmentation therefore appear in both implementations.

All11 guests pass440 fixed jobs,8,650,752 transactions and4,224 snapshots.
Record checksums and fixed application output agree across the native and
verified policies. Separate observers count1,572,880 native predicate calls
per policy and786,440 calls per verified version. This closes the native
changed-policy control for this synthetic workload, not broad application
usefulness or arbitrary input equivalence. mm_users remains a snapshot, not
an ownership/lifetime proof. Earlier late-limit ENOMEM after code rollback
remains. Native images change policy at boot; the prior retained-process
live-update evidence keeps its separate scope.
Raw: `results/ev-eval-20261016-17/`. All11 KVM guests use four vCPUs/2GiB
and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0
builds the unchanged C application. Kernel7.1.8 #6 stamps are retained from
the cached build; the two new image hashes distinguish their actual binaries.
The verified arm is partial native Linux with the inherited2,048-subprogram
cap versus upstream256, and unchanged million-instruction limit. No verifier
semantics, budget, JIT or write authority is changed.
