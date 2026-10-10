# px1-notifier-robust-rollback-20261010a

Raw: `results/px1-notifier-robust-rollback-20261010a/`. Date, storage and raw availability: [inventory](INDEX.md).

This native four-vCPU KVM fixture compares blocking notifier chains with raw chains protected by the fixture's mutex. Three callbacks own distinct state fields. The source varies which callback fails its apply action, whether it undoes its own change, and which compensation callback fails before reversing its field. Registration order differs from callback priority order. Text, notifier blocks and fields remain resident; no concurrent state writer or component replacement is exercised.

The [case CSV](px1-notifier-robust-rollback-20261010a.cases.csv) preserves every apply/compensation step, field state, return code and elapsed time, plus the completed pass and zero guest exit. The failing apply callback's own field remains changed unless it undoes it locally. Compensation visits preceding callbacks in forward priority order; if one compensation fails, later compensation stops and additional fields remain changed. The robust call retains the original apply failure, while the trace records the separate compensation failure. Successful no-failure apply retains all intended changes.

The original CSV retains command and guest identities. This bounded native result shows that notifier compensation does not supply an automatic state transaction; it establishes no eBPF admission, general rollback proof, safe unload or speedup. Timings include the fixture's synchronous call and clock operations. This review read saved outputs and ran no compiler or guest.

CSV extracts: [px1-notifier-robust-rollback-20261010a.001.csv](px1-notifier-robust-rollback-20261010a.001.csv), [px1-notifier-robust-rollback-20261010a.cases.csv](px1-notifier-robust-rollback-20261010a.cases.csv).

Reader inspection version: 9.
Table format revision: 2.
