# contributor-package-differentials-48cdc978-20261005.tar.gz

Recorded 2026-10-10 from `results/omp-package-differentials-48cdc978-20261005.tar.gz`. Run date 2026-10-05 (name); lane contributor; stored allocation 120,946,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/difftest/README.md](../../../docs/history/toolchain-before-end-state/difftest/README.md):

> - `results/d-difftest-20261001/host-check.log` — all kinds: linux vs linux
>   0 divergences; linux vs buggy caught.
> - `results/d-difftest-20261001/kvm-eventfd/console.log` — real KVM guest,
>   eventfd, 0 divergences.
> - `results/d-difftest-20261001/kvm-block/console.log` — real KVM guest with
>   `brd.ko` on `/dev/ram0`, 0 divergences.
> - `results/m3-char-difftest-fix2/difftest/console.log` — real KVM guest, char
>   kind, lane M3's source-derived provider vs native `mem.c`: 0 divergences.
>   `results/m3-char-difftest-seed99/` is a second seed (99, 500 ops).
> - `results/omp-package-differentials-48cdc978-20261005/{char,dummy,veth}-s{7,99,1234}/`
>   — the current generator's packages (char mask `0xce`, dummy `0x7e`, veth
>   `0x92`) vs a live component in real KVM at seeds 7/300, 99/500 and
>   1234/800, 0 divergences, produced by `run-package-differentials.sh` against
>   a coherent build (`7.1.8-00303-g48cdc9785170`, kernel `48cdc978`)
>   whose bzImage and modules share one vermagic.  `packages.tsv` carries these
>   dirs as documentary `evidence`; `check-coverage.sh` does not bind the dirs'
>   contents (which a gitlink move invalidates), only that each row's driver
>   runs a component differential — see `STATUS.md`.

Recorded command/input/tool observations:

- `omp-package-differentials-48cdc978-20261005/char-s1234/difftest/console.log`: [    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026
- `omp-package-differentials-48cdc978-20261005/veth-s1234/difftest/console.log`: [    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026
- `omp-package-differentials-48cdc978-20261005/veth-s99/difftest/console.log`: Booting from ROM...[    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026

Observed results (source statements, including failed attempts):

- `omp-package-differentials-48cdc978-20261005/char-s1234/difftest/console.log`: mount: mounting sysfs on /sys failed: No such file or directory
- `omp-package-differentials-48cdc978-20261005/char-s1234/difftest/verdict.txt`: DIFTTEST_KVM_PASS char linux(host) vs component(guest): 0 divergences seed=1234 qemu=0 out=/workspaces/repository/results/contributor-package-differentials-48cdc978-20261005/char-s1234/difftest
- `omp-package-differentials-48cdc978-20261005/char-s1234/difftest/console.log`: [    1.348705] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `omp-package-differentials-48cdc978-20261005/char-s1234/difftest/console.log`: [    1.383520] busybox (67) used greatest stack depth: 13848 bytes left
- `omp-package-differentials-48cdc978-20261005/dummy-s1234/difftest/console.log`: [    1.226695] busybox (68) used greatest stack depth: 13848 bytes left
- `omp-package-differentials-48cdc978-20261005/dummy-s1234/difftest/console.log`: mount: mounting sysfs on /sys failed: No such file or directory
- `omp-package-differentials-48cdc978-20261005/dummy-s1234/difftest/verdict.txt`: DIFTTEST_KVM_PASS net linux(host) vs component(guest): 0 divergences seed=1234 qemu=0 out=/workspaces/repository/results/contributor-package-differentials-48cdc978-20261005/dummy-s1234/difftest

The extract contains 112 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,192 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [contributor-package-differentials-48cdc978-20261005.tar.gz.001.csv](omp-package-differentials-48cdc978-20261005.tar.gz.001.csv).
