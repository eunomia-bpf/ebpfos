# Reproduction

Use the exact retained RT inputs in `identities.csv` and
`results/proto-sched-lock-body-cost-20261015-01/borrowed-derived.json.gz`:
`.build/rt-scheduler-frontier-20261015-07/closed-component`,
its matching `coherent-substrate-image/{vmlinux,vmlinux.o}`, SDK archive and
include overlay. `vmlinux.o` resolves to RT's retained native aggregate.
The C caller also uses SC's frozen original headers/build flags under
`/var/tmp/sc-native-inline-cr4-20261012/{source,image}`. Layout assertions are
checked against the execution image's native BTF. Paths are infrastructure
inputs, not promised durable files; rebuild matching source if retired.

Run `python3 experiments/proto/archive/performance/sched-lock-body-cost/run.py --out results/<fresh>
--stage build`, then `--stage forms`. Build stage snapshots only the small
already-derived scheduler object/IR/tables, not canonical whole-kernel data.
The exact original component ELF is `base.o`; ordinary re-emission is used only
for changed forms. `forms` rebuilds the C++ controllers as well as transforms.

Run `image.py --out results/<fresh> --machine-object <RT/vmlinux.o>
--vmlinux <RT/vmlinux>` from this directory. It links the native diagnostic
caller into a new image while retaining original BTF, not copying an image.
Then run `run.py` stages `native`, `compiled`, `context`, sequentially, avoiding
heavy host builds/audits during timing. The native arm is a separate KVM boot.
Normal replacements are load-only context controls, not live publication.

Run `replay.py`, `report.py`, `audit.py`, `controls.py`, `complete.py`, each with the same
`--out`. Audit/report defaults reflect this run's five ordered attempts;
update explicit source-archive paths if changing attempt order. The code keeps
failed raw outputs rather than promoting partial/failed loads to full admission.
Every C++ transformation stays in this prototype directory. No product pass,
kernel file, verifier/JIT limit or runtime binding mechanism is modified.
