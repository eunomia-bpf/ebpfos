# Pointer-producing calls and typed inputs

| Candidate / group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Remove the blanket pointer-result-call exclusion from checked input inference; scheduler native-pointee/scalar classes | 24 | 0 | 0 | 0 | Not run; no class admission |
| Earlier typing cohort and regression controls | 38 | 0 | 0 | 0 | Not run |

**Candidate removed from the worktree.** Only `housekeeping_update` changes its final object. Its incoming cpumask becomes typed, but the actual native call still receives `R1=scalar(umin=1)` loaded from a private `map_value` cache array. [Caller registers](TYPED-INPUT-ALLOCATION-20261015-registers.csv) retain saved-log evidence; [all functions](TYPED-INPUT-ALLOCATION-20261015.csv) retain unchanged stops. Next: preserve native pointer loads through U's real kernel-global storage, then measure the same class on WK's matching image. Opaque trace inputs additionally need a checked typed producer; no cast or trusted annotation is substituted for one.

The corrected scoped guest checks122 paired objects: the24-member class has16 rejected, seven unchecked and one common assembly refusal (`dl_add_task_root_domain`). All39 reused baseline objects match the preceding pushed comparison exactly; `account_user_time` still admits. New source units come from WK's retained prepared refresh, so this is a controlled candidate comparison, not an isolated delta against WK052501. Image15098517, four CPUs/4096 MiB, authority and verifier limits remain fixed. No entry executes or switches in place.

Thirty-two generic host controls pass. The changed body's inserted source checks increase5→6 (guard cost15→18 BPF slots,120→144 bytes); total body114→112 slots. [Per-function counts/costs](TYPED-INPUT-ALLOCATION-20261015-costs.csv) include support/driver instances; guard-free objects are host size diagnostics only. Runtime cycles are unmeasured; no candidate overhead ships.

Raw: `results/v-typed-input-allocation-20261015/`, frozen `checks.tar.gz`, `candidate.patch.gz`, `verdicts-2.json.gz`, `kvm/2.{serial,tar}.gz`. The first122-load guest wrongly excluded6935 dependency-table rows from the boundary instead of the827 module originals; its missing bindings are diagnostic only. Both guests remain saved. No production compiler, kernel, per-CPU or runtime change is landed.
