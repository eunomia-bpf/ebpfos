# Complete-source costs and generated instructions

Two ordinary native/compiled KVM pairs reverse guest order. Stable record
batches measure3721→1410ns / 2157→992ns, reductions of62.1% / 54.0%, with three samples per
version/guest. The new predicate deliberately changes downstream merge work;
these are policy workload costs. [Batch data](../usefulness/source-batches.csv),
[standard workload ratios](source-ratios.csv), [all jobs](source-workloads.csv).
BusyBox is1.010–1.049x native; pipe1.026–1.084x, round-robin
1.111–1.522x, accounting1.254–1.813x. These mixed costs include all272
installed entries and guest scheduling; they are not attributable only to
the memory policy.

Matching native ELF/JIT disassembly finds the original native root150bytes,
51 instructions and zero calls; full-source original JIT508bytes,
171 instructions and13 calls; revised JIT720bytes,229 instructions and16
calls. The root extents exclude separate read helpers. The focused recipe
retains four zero helper arguments before each source-read call; read helpers
have their own checked access, entry and return instructions. This identifies
code costs without subtracting guessed cycles or changing any safety check.
The load-only diagnostic caller in the CSV is not on the normal call path.
[Machine-code counts](source-code.csv), [reader](../source_code.py).

No new isolated per-call duration is measured for these bodies. Earlier
state-matched spans used different generated code and retain their own scope;
all-entry per-call costs remain open. Stream timestamps and bookkeeping
perturb stream measurements; stable batches use the separate ordinary path.
Raw: `results/ev-eval-20261016-16/`. The borrowed Linux7.1.8 #6 image, four vCPUs/2GiB and actual TSC readbacks are retained. This is partial native Linux with the inherited2,048-subprogram cap, versus upstream256, and unchanged million-instruction limit.
