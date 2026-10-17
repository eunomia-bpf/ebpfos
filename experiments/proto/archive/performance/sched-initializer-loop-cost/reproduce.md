# Reproduction

Read inputs in place. Only the derived component inputs are snapshotted;
canonical IR, BTF and images are not copied. Exact cohorts are in
cohort-identities.csv and RT's timed-group/cohort identity tables. Restore the
matching inputs if retired; newer compiler/native images define a new cohort.

```sh
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run.py --out results/<run> --stage build
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/image.py --out results/<run>
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/prepare-extra.py --out results/<run>
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run.py --out results/<run> --stage native
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run.py --out results/<run> --stage compiled
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run.py --out results/<run> --stage combined
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run.py --out results/<run> --stage context
```

The original measured121 compiled run used control-initial.cpp and the old356
rows for all forms. It exits2 after fifteen successful loads/timings and the
recorded inline-store refusal. To reproduce that negative attempt, build that
controller as`work/control` and supply the356-row table. Then restore the
current controller and run`combined` with its359 rows. The normal all-forms
controller/table command above deliberately still exposes the same mismatch;
never count the refused form as executed. A fully positive rerun can instead
run each selected form with its matching table. `prepare-extra.py` replays
all four objects byte-for-byte and extracts only final inline-parent writes.

For current137:

```sh
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run-current.py --out results/<run>/current137 --stage build
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/image.py --out results/<run>/current137 --machine-object .build/rt-scheduler-frontier-20261015-07/coherent-substrate-image/vmlinux.o --vmlinux .build/rt-scheduler-frontier-20261015-07/coherent-substrate-image/vmlinux
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run-current.py --out results/<run>/current137 --stage native
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run-current.py --out results/<run>/current137 --stage compiled
python3 experiments/proto/archive/performance/sched-initializer-loop-cost/run-current.py --out results/<run>/current137 --stage context
```

Build preserves the original baseline ELF, retaining the no-op re-emission
separately for BTF auditing. This measured run additionally executed the
re-emitted version before exact-original retiming. Report receipt paths name
that historical attempt order; adjust them for a new run, keeping the two
baselines separate. The exact measured transport and sources are compressed
inside each attempt. Source/IR manipulation uses C++ LLVM; Python orchestrates
and extracts records. No product path is changed.

After guests: report.py, report-current.py, audit.py, audit-current.py,
controls.py and complete.py accept`--out`. Run heavy host audits after timing
guests. Use matching RT libbpf/include overlay and frozen SC native compile
headers; the native fixture's BTF layout assertions catch header drift.
`run*.py --inputs DIR --vmlinux ELF` and`image.py --machine-object OBJECT
--vmlinux ELF` support restored inputs. Keep compressed failures and raw until
analysis/CSV are pushed, then remove finished owned results/builds.
