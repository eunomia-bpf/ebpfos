# Shared state behind an unchanged helper signature

**Question.** Does stock helper replacement reject a candidate compiled with
reordered state fields when its scalar call signature and map size match?

**Setup.** Two 32-byte records have the same C/BTF name, `shared_state`, but
swap the counter and marker offsets. The helper takes one scalar increment,
updates its counter, adds that result to a sum and returns it. A C++ controller
uses libbpf's C API to share maps and attach the candidate. Each trial calls
the original helper, the candidate, then the restored original. Four policies
have 16 trials each: no replacement, unchanged layout on shared storage,
reordered layout on shared storage, and reordered layout on separate storage
with explicit field transfer before publication and after detachment.
Native C helpers run in one KVM Linux boot; actual stock JIT helpers run in
another. All calls finish before publication or state transfer.

**Result.** Every reordered shared-map candidate loads and attaches. All 16
such trials per guest increment the old layout's marker, return that value as
the counter, and leave the final counter short by the candidate increment.
All other policies preserve the actual no-replacement counter history.
Native and JIT match 192 calls each, 128 trial rows and 768 stage rows across
both boots. All 49 stock loads admit and all 48 helper links attach and close;
unexpected errors and recursion misses are zero.

**What it teaches.** Callable signature compatibility and bounded map access
do not establish state-layout compatibility. Each compiled helper follows its
own offsets. The runtime must account for the layouts of state each function
accesses before sharing storage. The separate-storage control supplies an
explicit four-field transfer; it does not implement automatic migration.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[lesson](../../../../../archive/lessons/shared-state-layout-versus-call-prototype.md).
Compressed raw: `results/proto-shared-state-layout-20261011-01/`.
The first build and both boots pass. No product, image, kernel or verifier
change was made. Neither guest loads a native test module.

```sh
python3 experiments/proto/archive/process-versions/shared-state-layout/run.py --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/shared-state-layout/extract.py --run results/NEW-RUN
```

The runner reuses committed KVM transport and reads the existing image in
place. C is fixture input; C++ controls loading and replacement; Python only
builds, runs and extracts. Canonical IR, BTF and images are never copied.
Concurrent migration, aliases, whole-type user publication and preservation
of abstract state for arbitrary Linux objects remain open.
