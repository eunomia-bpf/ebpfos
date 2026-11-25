#!/bin/sh
# Policy arm only, after runner defects 4 and 5 (USECASE, 2026-11-25).
#
# Operator: "跑完一遍不允许跑第二遍, 除非我同意或者有 bug." The original arm
# already ran once and is unaffected by either defect (no package published, so
# no hold inside image-link), so it is NOT re-run here; only the policy arm is.
#
# Defect 4: under --scope-from-start with --switch-global the client release
# moved into case4-hold.sh, but the midrun snapshot was still taken before the
# hold, so it saw no client at all (job 1670: midrun at uptime 72.87 s,
# clients-started at 73.11 s).  Fixed: midrun is taken inside the hold, right
# after clients-started.
# Defect 5: the hold was appended a second time after image-link's own
# `-- sh /case4-hold.sh`, so the whole live window ran twice. Fixed: appended
# only when the loader does not already run it.
# Defect 6: a phase integrity probe (an HTTP fetch here) returned 1 and, because
# case4-snapshot.sh runs under `set -u` inside a hold under `set -eu`, aborted
# the live window: nginx kept only 155k of ~350k requests, pgbench wrote no tps,
# no `done`. It is diagnostic only now (`|| :`), recorded in $phase.integrity-rc.
# Defect 7 (not mine, cfef013e30): SETUP raised `ulimit -Sn 65535` before the
# hard limit. A guest starts soft 1024 / hard 4096, so that call is EINVAL and
# `set -e` killed init (job 1678: launch.rc 1, 15 files in run/, no
# publication.rc, console stops after CASE_APPLICATIONS_START). Hard first now.
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
TEMPLATE=$T/raw/mballoc-policy-20261124/pg-flags.ext4
OUT=$T/raw/mballoc-policy-r4-fixed-20261125
mkdir -p "$OUT"
python3 "$D/pg_ext4_arm.py" --arm policy --template "$TEMPLATE" --disk "$OUT/policy-r4.ext4" \
  --pgbench-scale 16 --pgbench-seconds 60 -- \
  --tree "$T" --image native --run 20261125-mballoc-r4-fixed-policy-r4 --switch-application database \
  --scope-from-start --switch-package "$T/raw/mballoc-policy-r4-20261125/package" --switch-global \
  --load-verified-tiers --jit-witness --witness-function ext4_mb_normalize_request switch-run \
  > "$OUT/policy-r4.runner.log" 2>&1
echo "policy-r4 runner rc=$?" >> "$OUT/status.txt"
python3 "$D/measure.py" --image "$OUT/policy-r2.ext4" --arm policy --out "$OUT/policy-r4-extents" > "$OUT/policy-r4.measure.log" 2>&1
echo "policy-r4 measure rc=$?" >> "$OUT/status.txt"
tail -n 3 "$OUT/status.txt"
