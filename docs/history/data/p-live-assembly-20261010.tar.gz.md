# p-live-assembly-20261010.tar.gz

Recorded 2026-10-10 from `results/p-live-assembly-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Live-input CSV cites
> `results/p-live-assembly-20261010.tar.gz`
> (expanded run `results/p-live-assembly-20261010/`): WK `110731` still references
> 66 removed `.build/u-endstate-kernel` objects. Both all-120 arms use LLVM 18.1.3,
> one frozen compiler, canonical IR/features and original ELF streamed from its
> existing archive, with 25 canonical descriptors. No canonical assets copied.
> Only the eight restored bodies use scoped WK `073245` compilation/stock KVM.
> `__fentry__`, `__sw_hweight32/64`, `ftrace_stub` and `ftrace_stub_graph` admit;
> `copy_page`, `__clear_pages_unrolled` and `memmove` compile but their pointer
> prototypes prevent own-body checking (V). Native/BPF family executions are
> separate, canonical native Linux / retained `070ca0e24` L1 respectively.
> Unsized recovery ranges, missing descriptors, unknown ABI and context state
> remain explicit requirements. The previous **35/47/38** report used available
> relocatable objects and different BTF; it is a different input set. WK's next
> full run supplies admission/closure attribution; no P-owned completed-run loss.

Recorded command/input/tool observations:

- `p-live-assembly-20261010/build-commands.md`: Frozen source base: compiler-base.txt; compiler-snapshot.tar.gz retains original tree and candidate header. Baseline includes baseline_asm_file_batch.h; candidate includes asm_file_batch.h. Both use clang++-18, LLVM 18.1.3, -std=c++17 -O2 and llvm-config-18 --cxxflags --ldflags --libs all --system-libs. batch.so additionally uses -fPIC -shared -DEBPFOS_ASM_BATCH_PLUGIN. assembly.so uses -fPIC -shared. bindings.so additionally compiles tools/ownership/btf_model.cpp with -I kernel/tools/lib -I kernel/tools/include -l:libbpf.so.1 -lelf -lz -lzstd. The
- `p-live-assembly-20261010/build-commands.md`: All120 invocation and stdin archive member: all120-commands.json, run-all.py. Canonical IR/BTF/features read in place; output overlays contain only lifted bodies/declarations. Normal WK scoped compilation/load and stage identities: scoped.py, scoped/summary.json, scoped/kvm/. Family/KVM commands: differential/commands.json. Fixture native ELF is a test-built executable, not a canonical image. No full-image compile/load run.

Observed results (source statements, including failed attempts):

- `p-live-assembly-20261010/differential/assembly-report.json`: functions[0].abi_failure=
- `p-live-assembly-20261010/differential/assembly-report.json`: functions[0].decode_failure=
- `p-live-assembly-20261010/scoped.log`: {'id': 0, 'function': 'copy_page', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 36, 'load_preparation': 'ready'}
- `p-live-assembly-20261010/scoped.log`: {'id': 1, 'function': '__clear_pages_unrolled', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 78, 'load_preparation': 'ready'}
- `p-live-assembly-20261010/scoped.log`: {'id': 2, 'function': '__fentry__', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 1, 'load_preparation': 'ready'}
- `p-live-assembly-20261010/baseline.json`: functions[119].decode_failure=No such file or directory
- `p-live-assembly-20261010/baseline.json`: functions[119].failure=No such file or directory
- `p-live-assembly-20261010/baseline.json`: functions[119].status=unavailable

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 145 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-live-assembly-20261010.tar.gz.001.csv](p-live-assembly-20261010.tar.gz.001.csv).
