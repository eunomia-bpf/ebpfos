# Remaining guest ownership review

Raw: `results/p-guest-legacy-20261012/` (gzip throughout).
[Key CSV](guest-legacy-20261012.csv) names every source candidate and repaired path.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Use the existing owned launcher in six Python and ten shell consumers | 0; harness repair | Eight host lifecycle controls and four collection controls pass; no new KVM workload |

Python consumers are M2 load/source/migration, U descriptor/atomic and the
per-CPU section test. Their existing 120/180/300-second limits become independent
guest limits; init requests power-off, and cleanup grants shutdown grace before
reclaiming the process group. Shell launchers keep their existing timeout and
debug-exit/reboot/power-off behavior while adding the parent-death exec chain.
Six Python and ten shell syntax/launch checks pass. The new shell-controller
SIGKILL control observes both owned descendants die. Existing shared-helper
[KVM transport evidence](guest-consumers-20261012.md) remains diagnostic;
none of these compiler workloads was rerun and no verifier gain is claimed.

Maintainer handoff: the source scan covers 289 QEMU-reference files.
After these sixteen repairs, **91 `experiments/proto/*/run.py` files still have
raw `Popen` sites alongside KVM launch arguments**; all are named in the CSV.
They remain source findings, not newly observed orphan processes. WK's protocol
test is a command-reference mock and is excluded. No other workstream's guest was
started, stopped or killed. The first edit stopped on U atomic's different
init-loop spelling before writing it; its explicit correction is retained.
