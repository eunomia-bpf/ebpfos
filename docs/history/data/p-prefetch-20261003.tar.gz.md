# p-prefetch-20261003.tar.gz

Recorded 2026-10-10 from `results/p-prefetch-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 128,094,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/prefetch-hint/STATUS.md](../../../experiments/p-planner/prefetch-hint/STATUS.md):

> - Generic P rule recognizes an alternative whose only machine paths are `prefetcht0` and `prefetchw`, and removes the cache hint before BPF codegen. It does not remove memory accesses or verifier-visible safety checks.
> - On the matching BusyBox image and 1,015 exact IR joins, the exact `queued_spin_lock_slowpath` unit changed from P `changed=0, unmapped=29` to `changed=1, unmapped=28`. The rule removes one exact form; 805 selected roots remain blocked at x86 preflight in both arms. Pipe-write slice: 1/16 in both arms.
> - Full real four-vCPU KVM set at pinned pass revision `7e5b265e`: control **141 BPF / 20 stock-verifier admissions**, candidate **136 BPF / 21 admissions**. The arms also differ on functions with no prefetch in their selected unit, including `chacha_permute` where both P passes report `changed=0`; from one identical input unit both P outputs are byte-identical. Therefore **no compiled or verified count change is attributable to this rule**. These admission counts are standalone synthetic `syscall` load probes, not live compiled execution; arena isolation is not verification.
> - LLVM 18.1.3; guest Linux 7.1.8+. Image SHA-256 `e6e42c44886d3186652bac733e4a9a252453098a0ec135a7ae0cecdc3fb8f98e`; IR SHA-256 `6c2b8a9352583eaeaba7751fdd3659e63986d1971d6ff81ad3cb57d2b54c2a16`.
> - Raw paired coverage, compiler logs, guest logs, and candidate source hashes: `results/p-prefetch-20261003/`. Next: take a sole-form blocker with an exact, route-safe effect; the current prefetch form shares two other unmapped forms in the spinlock closure.

Recorded command/input/tool observations:

- `p-prefetch-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Fri Oct  2 23:20:43 UTC 2026
- `p-prefetch-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Fri Oct  2 23:20:43 UTC 2026
- `p-prefetch-20261003/candidate/work/14327/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/14327/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/14327.o
- `p-prefetch-20261003/candidate/work/12511/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/12511/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/12511.o
- `p-prefetch-20261003/candidate/work/14915/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/14915/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/14915.o
- `p-prefetch-20261003/candidate/work/11222/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/11222/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/11222.o
- `p-prefetch-20261003/candidate/work/11518/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/11518/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/11518.o
- `p-prefetch-20261003/candidate/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-prefetch-20261003/candidate/work/6345/abi.bc -o /workspaces/repository/results/p-prefetch-20261003/candidate/objects/6345.o

Observed results (source statements, including failed attempts):

- `p-prefetch-20261003/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-prefetch-20261003/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-prefetch-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `p-prefetch-20261003/candidate/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-prefetch-20261003/candidate/inventory/functions.tsv`: numeric.internal_calls.count=20787
- `p-prefetch-20261003/candidate/inventory/functions.tsv`: numeric.donor_calls.count=20787
- `p-prefetch-20261003/candidate/inventory/functions.tsv`: numeric.indirect_calls.count=20787
- `p-prefetch-20261003/candidate/guests/0/qemu-exit-code.txt`: 0
- `p-prefetch-20261003/candidate/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `p-prefetch-20261003/candidate/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `p-prefetch-20261003/control/machine-table.tsv`: counts.kind.asm=572
- `p-prefetch-20261003/control/machine-table.tsv`: counts.kind.intrinsic=2
- `p-prefetch-20261003/control/machine-table.tsv`: counts.kind.module_asm=384
- `p-prefetch-20261003/control/machine-table.tsv`: counts.call_kind.call=563
- `p-prefetch-20261003/control/machine-table.tsv`: counts.call_kind.callbr=11
- `p-prefetch-20261003/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 137,489 observation/field/table rows from 119 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,840 regular files and read 4,193 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-prefetch-20261003/candidate/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/12511/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/14915/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/13271/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/13275/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-prefetch-20261003/candidate/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

105 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-prefetch-20261003.tar.gz.001.csv](p-prefetch-20261003.tar.gz.001.csv), [p-prefetch-20261003.tar.gz.002.csv](p-prefetch-20261003.tar.gz.002.csv), [p-prefetch-20261003.tar.gz.003.csv](p-prefetch-20261003.tar.gz.003.csv), [p-prefetch-20261003.tar.gz.004.csv](p-prefetch-20261003.tar.gz.004.csv), [p-prefetch-20261003.tar.gz.005.csv](p-prefetch-20261003.tar.gz.005.csv), [p-prefetch-20261003.tar.gz.006.csv](p-prefetch-20261003.tar.gz.006.csv), [p-prefetch-20261003.tar.gz.007.csv](p-prefetch-20261003.tar.gz.007.csv), [p-prefetch-20261003.tar.gz.008.csv](p-prefetch-20261003.tar.gz.008.csv), [p-prefetch-20261003.tar.gz.009.csv](p-prefetch-20261003.tar.gz.009.csv), [p-prefetch-20261003.tar.gz.010.csv](p-prefetch-20261003.tar.gz.010.csv), [p-prefetch-20261003.tar.gz.011.csv](p-prefetch-20261003.tar.gz.011.csv), [p-prefetch-20261003.tar.gz.012.csv](p-prefetch-20261003.tar.gz.012.csv), [p-prefetch-20261003.tar.gz.013.csv](p-prefetch-20261003.tar.gz.013.csv), [p-prefetch-20261003.tar.gz.014.csv](p-prefetch-20261003.tar.gz.014.csv), [p-prefetch-20261003.tar.gz.015.csv](p-prefetch-20261003.tar.gz.015.csv).
