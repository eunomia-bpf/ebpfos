# u-typed-memory-20261010.tar.gz

Recorded 2026-10-10 from `results/u-typed-memory-20261010.tar.gz`. Run date 2026-10-10 (name); lane U; stored allocation 6,189,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-kernel-memory/README.md](../../../tests/typed-kernel-memory/README.md):

> ```sh
> python3 tests/typed-kernel-memory/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-endstate-kernel/vmlinux \
>   --types-plugin .build/wk-whole-kernel/20261010T001808Z/types.so \
>   --build .build/u-typed-memory \
>   --out results/u-typed-memory-20261010
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-typed-memory-20261010/attempt-1/candidate.serial.log`: libbpf: prog 'control': BPF program load failed: -EACCES
- `u-typed-memory-20261010/attempt-1/candidate.serial.log`: libbpf: prog 'control': failed to load: -EACCES
- `u-typed-memory-20261010/attempt-1/candidate.serial.log`: libbpf: BTF loading error: -EINVAL
- `u-typed-memory-20261010/attempt-1/candidate.serial.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `u-typed-memory-20261010/attempt-1/candidate.serial.log`: BPF input=0 result=0 rc=0
- `u-typed-memory-20261010/wrong-config-build.log.gz`: 500 | sta   t14 | i#c  d_e_failnwea y_s__citnxl_ibntef _calcaqsusi_r#e#s_(n.a.m.e)# #___ta tctlraisbsu_t#e#___n(a(mbet##_confst_rductor(_etype c*l) \
- `u-typed-memory-20261010/wrong-config-build.log.gz`: 500 | st  a561t | i_c_ D_E_FaIlNwEa_yUsN_LiOnClKi_nGeU AcRlDa(s_sn_a#m#e_,n a_mtey#p#e_,t  _cunllaoscsk, __#_#V_An_aAmReG#S#___c)o       n        s\t
- `u-typed-memory-20261010/wrong-config-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#27)

The extract contains 2,778 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 162 regular files and read 87 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-typed-memory-20261010.tar.gz.001.csv](u-typed-memory-20261010.tar.gz.001.csv).
