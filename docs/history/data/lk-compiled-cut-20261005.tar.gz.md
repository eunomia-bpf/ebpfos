# lk-compiled-cut-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-compiled-cut-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 14,221,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/P/U/M3/S compiled-cut handoff (2026-10-05):** C++
> `--derive-cut-components --cut-selection compiled` derives unassigned groups
> from emitted-object evidence before independent admission. Default `admitted`
> is unchanged; R's explicit `compiler_emitted` excludes compiler-side failures.
> No M3 boundary/ownership is changed and no admission is inferred. Exact 6dff
> M3/BTF/units/census: 15 admitted singleton groups -> **154 compiled groups /
> 330 members**, largest 121; per-function **751 compiled / 19 admitted of
> 994** unchanged. Real native-cut fixture/stock feedback joins three functions;
> global reader rejects unbounded access (**139 us**), static retry loads **2
> programs / 3 fixture sources / global 2, static 1 / copies 4 / duplication
> 1.33**, **48 CPU 0–3 comparisons / verification 218 us / scope joins 0**.
> Its two syscall entries are a diagnostic subset, not all manifest exports or
> Linux publication. Complete real three-member `cut:_raw_read_lock` build
> fails `llc` on `_raw_read_unlock` x86 `{@cce}` / `{rsp}` constraints; no ELF
> or admission remains. The subsequent section-fact fix above resolves this
> codegen failure; its original reproduction is raw
> `locking/codegen.log` in `results/lk-compiled-cut-20261005.tar.gz`. Planned
> global/static 2/1, copies 5, duplication 1.67, scope joins 0. **Programs loaded
> 2 / admitted fixture functions 3 / costs unmeasured / linked composed 0 /
> BusyBox gain 0**. R's separate 6dff count stays **16 clean running / 19 bound
> of 994**. General L1 import emission/full linked publication/shared-placement
> measurement remain open. Deleted producers a [context excerpt ends]

Recorded command/input/tool observations:

- `lk-compiled-cut-20261005/locking/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/compiled-cut/locking/subprograms.bc -o /workspaces/repository/.build/lk-component-linker/compiled-cut/locking/linked.o
- `lk-compiled-cut-20261005/static-kvm/console.log`: [    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026
- `lk-compiled-cut-20261005/static-kvm/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

Observed results (source statements, including failed attempts):

- `lk-compiled-cut-20261005/locking/codegen.log`: error: couldn't allocate output register for constraint '{@cce}' at line 2147891561
- `lk-compiled-cut-20261005/locking/codegen.log`: error: couldn't allocate output register for constraint '{rsp}' at line 2149921783
- `lk-compiled-cut-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-compiled-cut-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-compiled-cut-20261005/admitted-plan/plan.json`: ambiguous_members.put_ucounts[0]=struct:hlist_nulls_node
- `lk-compiled-cut-20261005/summary.json`: locking_build.admitted=null
- `lk-compiled-cut-20261005/summary.json`: locking_build.composed_count=null
- `lk-compiled-cut-20261005/cohort-controls/controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/.build/lk-component-linker/link', '--manifest', '/tmp/lk-cohort-adapter-p4bn3f3f/manifest.json.gz', '--plan-out', '/tmp/lk-cohort-adapter-p4bn3f3f/adapter/plan.json', '--coverage', '/tmp/lk-cohort-adapter-p4bn3f3f/coverage.tsv']' returned non-zero exit status 1.

The extract contains 39,701 observation/field/table rows from 71 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 166 regular files and read 124 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- lk-compiled-cut-20261005/admitted-plan/cut-manifest.json: 42740272 bytes of text not read
- lk-compiled-cut-20261005/compiled-plan/cut-manifest.json: 43488236 bytes of text not read
- lk-compiled-cut-20261005/static-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/recorded-manifest-6dff.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read
- lk-compiled-cut-20261005/context-controls/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/compiled-control/source-controls/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/compiled-control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/global-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [lk-compiled-cut-20261005.tar.gz.001.csv](lk-compiled-cut-20261005.tar.gz.001.csv), [lk-compiled-cut-20261005.tar.gz.002.csv](lk-compiled-cut-20261005.tar.gz.002.csv), [lk-compiled-cut-20261005.tar.gz.003.csv](lk-compiled-cut-20261005.tar.gz.003.csv), [lk-compiled-cut-20261005.tar.gz.004.csv](lk-compiled-cut-20261005.tar.gz.004.csv), [lk-compiled-cut-20261005.tar.gz.005.csv](lk-compiled-cut-20261005.tar.gz.005.csv).
