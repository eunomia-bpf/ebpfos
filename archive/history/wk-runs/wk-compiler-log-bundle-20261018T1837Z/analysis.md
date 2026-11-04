# Completed compiler logs compacted without losing diagnostics

Raw: `results/wk-open-image-20261018T032107Z/compile.zip`. The adjacent `compile-bundle-before.json.gz` retains every original member hash; `compile-bundle-readback.json.gz` records the check. The [counts](counts.csv) cover 352,092 existing gzip log files. Before removing their expanded directory, all 43 final-census analysis/CSV files matched origin/main, and no process referenced the directory.

Every original gzip byte survives in the ZIP: CRC checks and every member SHA-256 match, with no additions or omissions. The shared `RawDirectory` and report reader reproduce all 11,044 noncompiled raw-row diagnostics with an identical digest. The [population](diagnostic-scope.csv) is 9,778 canonical originals plus 1,266 auxiliary/metadata rows. The receipt field `compiler_failure_rows` names that full raw population; it is not an additional-original or admission count.

Allocated regular-file path bytes change **1,442,168,832→158,056,448**. These are path counters, not unique storage or net filesystem reclamation. Final units, ELF objects, field authority, verdicts and real verifier archives remain available for the active comparison. Canonical IR/BTF/images are untouched. This operation adds zero compiler calls, KVM boots, links or admissions.

The supervisor now calls the same bundler after its controller exits with a terminal `pending=0` result. [Twelve host controls](controls.csv) retain pending logs and check completed-reader bytes. The [replacement supervisor](supervisor.csv) adopts the unchanged compiler PID 1151738 under one exclusive lease; the 12-hour coverage cadence stays unchanged. Actual control/reload receipts are under `results/wk-open-image-20261018T152115Z/terminal-bundle-*.json.gz`.

Two initial host intake errors stop before process mutation: the first assumes argv[1] is the script despite Python's `-P` option; its first local correction has a syntax error. The corrected intake checks membership in the actual argv and replaces only the supervisor. No compiler or KVM work restarts, and host controls receive no kernel-execution credit.
