# BusyBox shell tool selection differs from the host shell

The [AUDIT-005 controls](../../experiments/audit/2026-10-31/audit-005/analysis.md) initially failed inside Linux's `merge_config.sh`: the guest selected BusyBox readlink, which does not support `-m`.

Staging GNU readlink alone, then staging it in a separate directory prepended to PATH, did not fix the BusyBox-shell run. The passing control supplies dash for the invoked shell and `/bin/sh`, together with GNU make and readlink in that separate directory. Linux's merge script then sees the host tools it expects. The guest's BusyBox remains available for init and result export.

This is a guest dependency/setup fact, not evidence that the kernel config procedure failed. Raw failed attempts and the passing GNU-shell execution remain under `results/audit-005/`.
