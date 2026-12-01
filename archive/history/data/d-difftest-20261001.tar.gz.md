# d-difftest-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/d-difftest-20261001.tar.gz`. Run date 2026-10-01 (name); workstream D; stored allocation 20,955,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/difftest/README.md](../../../docs/history/toolchain-before-end-state/difftest/README.md):

> - `results/d-difftest-20261001/host-check.log` — all kinds: linux vs linux
>   0 divergences; linux vs buggy caught.
> - `results/d-difftest-20261001/kvm-eventfd/console.log` — real KVM guest,
>   eventfd, 0 divergences.
> - `results/d-difftest-20261001/kvm-block/console.log` — real KVM guest with
>   `brd.ko` on `/dev/ram0`, 0 divergences.
> - `results/m3-char-difftest-fix2/difftest/console.log` — real KVM guest, char
>   kind, workstream M3's source-derived provider vs native `mem.c`: 0 divergences.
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

- `d-difftest-20261001/kvm-block/console.log`: [    0.000000] Linux version 7.1.8-00142-ge8e495f9d4a1-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #26 SMP PREEMPT_DYNAMIC Thu Oct  1 10:28:09 UTC 2026
- `d-difftest-20261001/kvm-pipe/console.log`: [    0.000000] Linux version 7.1.8-00115-g08efae4d4261-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #8 SMP PREEMPT_DYNAMIC Thu Oct  1 08:48:21 UTC 2026
- `d-difftest-20261001/kvm-eventfd/console.log`: [    0.000000] Linux version 7.1.8-00115-g08efae4d4261-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #8 SMP PREEMPT_DYNAMIC Thu Oct  1 08:48:21 UTC 2026
- `d-difftest-20261001/kvm/console.log`: [    0.000000] Linux version 7.1.8-00115-g08efae4d4261-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #8 SMP PREEMPT_DYNAMIC Thu Oct  1 08:48:21 UTC 2026

Observed results (source statements, including failed attempts):

- `d-difftest-20261001/host-check/pipe-buggy/divergence.txt`: DIVERGENCE line 1
- `d-difftest-20261001/host-check/eventfd-buggy/divergence.txt`: DIVERGENCE line 5
- `d-difftest-20261001/host-check/block-buggy/divergence.txt`: DIVERGENCE line 14494
- `d-difftest-20261001/host-selftest.log`: DIFTTEST_PASS linux vs linux: 0 divergences ops=400 seed=7 out=/workspaces/repository/results/d-difftest-20261001/host-selftest/self
- `d-difftest-20261001/host-check/pipe-buggy/divergence.txt`: lhs: W       4095   0 7b58e285 00000000
- `d-difftest-20261001/host-check/pipe-buggy/divergence.txt`: rhs: W       4096   0 b6121faf 00000000
- `d-difftest-20261001/host-check/eventfd-buggy/divergence.txt`: lhs: D0 3a30000000000000
- `d-difftest-20261001/host-check/eventfd-buggy/divergence.txt`: rhs: D0 0100000000000000
- `d-difftest-20261001/kvm/console.log`: [    0.000000] Command line: console=ttyS0 panic=-1
- `d-difftest-20261001/kvm/console.log`: [    1.602682] faux_driver regulatory: Direct firmware load for regulatory.db failed with error -2
- `d-difftest-20261001/kvm.log`: DIFTTEST_KVM_PASS linux(host) vs linux(guest): 0 divergences seed=7 qemu=0 out=/workspaces/repository/results/d-difftest-20261001/kvm
- `d-difftest-20261001/host-selftest/buggy/divergence.txt`: DIVERGENCE line 1
- `d-difftest-20261001/host-selftest/buggy/divergence.txt`: lhs: W       4095   0 68921219 00000000
- `d-difftest-20261001/host-selftest/buggy/divergence.txt`: rhs: W       4096   0 430e1108 00000000

The extract contains 48 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 100 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [d-difftest-20261001.tar.gz.key-001.csv](d-difftest-20261001.tar.gz.key-001.csv).
