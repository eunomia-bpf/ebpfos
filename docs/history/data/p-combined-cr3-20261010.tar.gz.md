# p-combined-cr3-20261010.tar.gz

Recorded 2026-10-10 from `results/p-combined-cr3-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Combined-CR3 CSV cites
> `results/p-combined-cr3-20261010.tar.gz`
> (expanded run `results/p-combined-cr3-20261010/`): frozen WK `073245` stages,
> LLVM 18.1.3, canonical 25-descriptor BTF in both scoped arms. The baseline
> refuses `MOV64rc`; stock KVM validates the candidate's named global body,
> with unchanged limits. The family runs separately on retained L1 `070ca0e24`:
> native Linux's unchanged CR3 read/reload functions are called through a test
> transport; BPF executes the MC-lifted pair. Canonical test-run returned `-524`
> before any case. TLB invalidation, interrupts and task switches are untested.
> A metadata-negative failure and mixed-header plugin crash are retained; strict
> MC parsing and a coherent binding-plugin rebuild repair them. No P-owned loss
> in completed WK; core hubs still need descriptor/type or U GS rules. This
> inline-only change does not rerun the prior all-120 **35/47/38 plus one variant**
> overlay. No separate whole-image compilation/load batch; WK measures its gain.

Recorded command/input/tool observations:

- `p-combined-cr3-20261010/differential/lift.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-control-read-20261010/bindings.so -load-pass-plugin=/workspaces/repository/.build/p-control-read-20261010/assembly-final.so -passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,verify /workspaces/repository/.build/p-control-read-20261010/family/driver.bc -o /workspaces/repository/.build/p-control-read-20261010/family/lifted.bc
- `p-combined-cr3-20261010/build-commands.md`: Compiler source: compiler-snapshot.tar.gz, source base in compiler-base.txt.
- `p-combined-cr3-20261010/build-commands.md`: Both assembly plugins use the same source/header snapshot. Candidate uses

Observed results (source statements, including failed attempts):

- `p-combined-cr3-20261010/scope.log`: [{"arm": "baseline", "function": "bpf_ebpfos_x86_reload_cr3", "stage": "assembly-requirements", "message": "error: unlowered x86 assembly: opcode=MOV64rc; effect instruction requires its lowering: MOV64rc in bpf_ebpfos_x86_reload_cr3 at line 3838", "compiled": false}, {"arm": "candidate", "function": "bpf_ebpfos_x86_reload_cr3", "stage": "compiled", "message": "", "compiled": true, "instructions": 4}]
- `p-combined-cr3-20261010/differential/lift.log`: LLVM ERROR: out of memory
- `p-combined-cr3-20261010/differential-final/native-execution.log`: WRITE_RUN_ERROR function=0 seed=0 error=-524 result=0 errno=524
- `p-combined-cr3-20261010/differential-final/native-verifier.log`: processed 69 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `p-combined-cr3-20261010/controls-first.log`: AssertionError: '!ebpfos.koperation.func !' unexpectedly found in '; ModuleID = \'/tmp/tmpy3kcwt6d/input.ll\'\nsource_filename = "/tmp/tmpy3kcwt6d/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe() {\n  %1 = call i64 asm sideeffect ".byte 0xb7,0x35,0x06,0x00,0x00,0x00,0x00,0x00\\0A.byte 0x85,0x40,0x00,0x00,0x65,0x00,0x00,0x00", "={r0},~{r1},~{r2},~{r3},~{r4},~{r5},~{memory}"(), !ebpfos.koperation.func !1\n  ret i64 0\n}\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"reload_cr3", i32 101}\n!1 = !{i32 101}\n'
- `p-combined-cr3-20261010/controls-first.log`: FAILED (failures=1)
- `p-combined-cr3-20261010/family.log`: IndentationError: expected an indented block after 'if' statement on line 284

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-combined-cr3-20261010.tar.gz.001.csv](p-combined-cr3-20261010.tar.gz.001.csv).
