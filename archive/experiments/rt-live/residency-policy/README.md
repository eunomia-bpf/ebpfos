# Shared-page residency policy case

This experiment is closed as a negative usefulness result. It runs two
helper-mediated Linux residency policies; it does not provide independent
compiled allocator algorithms. [Results and limits](../../../../experiments/rt-live/residency-policy-20261019-01-analysis.md).

The baseline comes from unmodified configured `mm/mlock.c`. The authored
`eager.c` retains that TU but makes mlock2 choose eager VM_LOCKED population.
Compile each through `tools/rt.py source --manifest MANIFEST ... --through
prepare`, using the ordinary configured `mm/.mlock.o.cmd` recipe and matching
image/BTF/native boundary inputs. Each manifest names `__x64_sys_mlock2` and the
actual C source. Exact executed argv and manifests are archived under
`results/rt-residency-policy-20261019-01/`; no fixture guest runner is used.

The eager variant intentionally overrides the deferred hint. Native Linux uses
flags0/1 as the corresponding policy oracle; compiled workers always request
flag1 and get the selected policy. This is not unchanged-argument resource
behavior equivalence for arbitrary mlock2 calls.

```sh
clang-18 -O2 -static experiments/rt-live/residency-policy/application.c -o BUILD/memory-app
python3 experiments/rt-live/residency-policy/plan.py --image BZIMAGE --controller CONTROLLER \
  --manager FUNCTION_MANAGER --task-manager TASK_MANAGER \
  --application BUILD/memory-app --demand DEMAND/prepared.json.gz \
  --eager EAGER/prepared.json.gz --jobs 32 256 --out BUILD/plan
python3 tools/rt.py run --guest-jobs 1 --plan BUILD/plan/plan.json \
  --work BUILD/run --out RESULTS/run
```

Run these commands from the repository root. For the observed
pair use `--observer OBSERVER.o --jobs 8 32`; both cost repeats omit observers.
The application scans/indexes the same initialized memfd. Pagemap/PFN,
UNEVICTABLE, VmLck, PTE presence, data and unmap checks are real guest checks.
Uniform demand/eager, mixed, reverse and native-restored phases stay in the plan.

```sh
python3 experiments/rt-live/residency-policy/analyze.py \
  --raw results/rt-residency-policy-20261019-01 \
  --out archive/experiments/rt-live/residency-policy-20261019-01-data/application
python3 -m unittest runtime.tests.test_application_comparison
```
