# p-ntstores-20261010.tar.gz

Recorded 2026-10-10 from `results/p-ntstores-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p ntstores 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-ntstores-20261010/commands.txt`: clang++-18 $(llvm-config-18 --cxxflags --ldflags --libs all --system-libs) -std=c++17 -O2 -shared -fPIC tools/componentizer/plan/x86_ir_pass.cpp -o .build/p-pattern-20261010/candidate.so
- `p-ntstores-20261010/commands.txt`: make -C .build/p-ntstore-source-20261010 O=/workspaces/repository/.build/p-ntstore-kernel-20261010 LLVM=1 -j6 bzImage
- `p-ntstores-20261010/commands.txt`: EBPFOS_TYPE_BTF=.build/p-ntstore-kernel-20261010/vmlinux .build/p-pattern-20261010/batch /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc results/p-ntstores-20261010/catalog.json /workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv /workspaces/canonical/20261006-2d3e88d9f/vmlinux results/p-ntstores-20261010/all-120.bc results/p-ntstores-20261010/all-120.json --kop-bindings-plugin .build/p-pattern-20261010/bindings.so

Observed results (source statements, including failed attempts):

- `p-ntstores-20261010/mc-tests-first.log`: FAIL: test_missing_binding_and_unsupported_prefix_context_stay_open (__main__.Ntstore.test_missing_binding_and_unsupported_prefix_context_stay_open) (instruction='rep movnti ${1:q},($0)', bindings=True)
- `p-ntstores-20261010/mc-tests-first.log`: AssertionError: '!ebpfos.koperation.func' unexpectedly found in '; ModuleID = \'/tmp/tmptj55upal/input.ll\'\nsource_filename = "/tmp/tmptj55upal/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @store(ptr %address, i64 %value) {\n  call void asm sideeffect "", "~{memory}"()\n  call void @p.inline.mc(ptr %address, i64 %value)\n  call void asm sideeffect "", "~{memory}"()\n  ret void\n}\n\n; Function Attrs: alwaysinline\ndefine private void @p.inline.mc(ptr %0, i64 %1) #0 {\nmachine.entry:\n  br label %pc.0\n\npc.0:                                             ; preds = %m
- `p-ntstores-20261010/mc-tests-first.log`: FAIL: test_widths_and_address_modes (__main__.Ntstore.test_widths_and_address_modes) (part='k', address='($0)')
- `p-ntstores-20261010/scoped-results-first.json`: [1].own_body_verdict=not_checked
- `p-ntstores-20261010/scoped-results-first.json`: [1].failed_subprogram=null
- `p-ntstores-20261010/family-before.log`: error: unlowered x86 assembly: opcode=TEST64rr; instruction or operand lowering required in write_closure_driver

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 85 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-ntstores-20261010.tar.gz.001.csv](p-ntstores-20261010.tar.gz.001.csv).
