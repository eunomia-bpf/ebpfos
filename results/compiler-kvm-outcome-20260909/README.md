# Compiler guest/QEMU outcome checks

The production runner previously ignored nonzero QEMU exit status when serial
CPU/PASS markers existed. It now rejects those exits and contradictory guest
FAIL, and records runner exit separately from QEMU exit. Validation executed
the actual shell block from run-upstream-jit-compiler-kvm.sh in temporary
directories: retained v82 raw serial failure plus controlled timeout, QEMU
error, contradictory guest, missing CPU and normal guest-stage inputs.
checks.json retains results. Shell syntax validation also passed.

Only the first case uses real prior KVM output. Controlled cases are runner
regressions, not VM executions. Normal guest-stage acceptance still requires
artifact identity/format validation. No new BusyBox or formal result.
