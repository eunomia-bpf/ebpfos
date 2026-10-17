# Reproduction

Use unique output directories. Canonical IR/BTF/images are read in place;
only the derived scheduler component inputs are snapshotted. Required inputs
are RT's timed-component and P's timed-context native image/object, with
identities in identity.csv/artifacts.csv and RT's timed-group-data/identity.csv.
If retired, restore/rebuild that matching cohort before reproducing; latest
sources are a new experiment, not the same comparison.

```sh
python3 experiments/proto/archive/performance/sched-placement-linked-cost/run.py --out results/<run> --stage build
python3 experiments/proto/archive/performance/sched-placement-linked-cost/image.py --out results/<run>
python3 experiments/proto/archive/performance/sched-placement-linked-cost/run.py --out results/<run> --stage native
python3 experiments/proto/archive/performance/sched-placement-linked-cost/run.py --out results/<run> --stage compiled
python3 experiments/proto/archive/performance/sched-placement-linked-cost/run.py --out results/<run> --stage context
python3 experiments/proto/archive/performance/sched-placement-linked-cost/report.py --out results/<run>
python3 experiments/proto/archive/performance/sched-placement-linked-cost/audit.py --out results/<run>
python3 experiments/proto/archive/performance/sched-placement-linked-cost/controls.py --out results/<run>
python3 experiments/proto/archive/performance/sched-placement-linked-cost/complete.py --out results/<run>
```

`run.py --inputs DIR --vmlinux ELF` and `image.py --machine-object OBJECT
--vmlinux ELF` accept restored frozen inputs. The same matching libbpf archive
and include overlay must remain available in RT's build directory. The native
fixture uses SC's frozen native compile headers/toolchain; complete BTF layout
assertions catch source layout drift. `complete.py --original-image DIR`
accepts the matching source ELF/machine object directory. Its executed-source
and failed-build receipts refer to this run's numbered attempts; adjust those
receipt paths when deliberately changing the recipe/order.

Compiler code is C++ LLVM; Python only orchestrates builds/guests and extracts
reports. Dependencies on previous prototypes are committed C++ recognizers,
declaration readers, native BTF retention and ELF readers. No product path is
changed. Run timings without a simultaneous heavy host build/audit. Retain
compressed failures and all negative/outlier samples until analysis/CSVs are
pushed, then retire finished owned raw outputs.
