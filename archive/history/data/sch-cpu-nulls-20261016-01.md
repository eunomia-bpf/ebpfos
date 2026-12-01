# sch-cpu-nulls-20261016-01

Recorded 2026-10-10 from `results/sch-cpu-nulls-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md](../../archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md):

> **Scheduler235/827 linked (+1);277 bindings together.** Core91/331,
> fair25/87, rt5/42, deadline17/76. New: `wake_up_if_idle`.
> All23 file counts, all827 functions.
> No file is complete. Raw: `results/sch-cpu-nulls-20261016-01/`.

Recorded command/input/tool observations:

- `sch-cpu-nulls-20261016-01/class/3961/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-nulls-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3961/image.bc -o /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3961/unit.bc
- `sch-cpu-nulls-20261016-01/class/3939/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-nulls-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3939/image.bc -o /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3939/unit.bc
- `sch-cpu-nulls-20261016-01/class/3896/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-nulls-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3896/image.bc -o /workspaces/repository/.build/sch-cpu-nulls-20261016-01/class/3896/unit.bc

Observed results (source statements, including failed attempts):

- `sch-cpu-nulls-20261016-01/storage-regression2.log.gz`: subprocess.CalledProcessError: Command '['/workspaces/repository/.build/sch-cpu-nulls-20261016-01/pahole/pahole', '-J', '--btf_features=var,global_var,type_tag', '/workspaces/repository/results/sch-cpu-nulls-20261016-01/storage-controls2/native.o']' returned non-zero exit status 127.
- `sch-cpu-nulls-20261016-01/controls-build.log.gz`: /workspaces/repository/.build/sch-cpu-nulls-20261016-01/source/tools/componentizer/native_set/test_cpu_instance_nulls.cpp:35:3: error: 'auto' deduced as 'IntegerType' in declaration of 'i64' and deduced as 'PointerType' in declaration of 'ptr'
- `sch-cpu-nulls-20261016-01/storage-final-build.log.gz`: {"argv": ["clang++-18", "-O2", "/workspaces/repository/.build/sch-cpu-nulls-20261016-01/source/tools/componentizer/native_set/kernel_global_storage_pass.cpp", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-fexceptions", "-I", "/workspaces/repository/.build/sch-cpu-nulls-20261016-01/project-headers/kernel/tools/lib", "-I", "/workspaces/repository/.build/sch-cpu-nulls-20261016-01/project-headers/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs",
- `sch-cpu-nulls-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-cpu-nulls-20261016-01/final/3733/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":5,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"update_rq_clock","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":5,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-cpu-nulls-20261016-01/final/3733/component/entry-sites.json.gz`: entries[0].status=prepared
- `sch-cpu-nulls-20261016-01/final/3733/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-cpu-nulls-20261016-01/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-cpu-nulls-20261016-01/final/3733/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-cpu-nulls-20261016-01/final/3733/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,096 regular files and read 1,778 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-cpu-nulls-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-nulls-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-nulls-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-nulls-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-nulls-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-nulls-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-cpu-nulls-20261016-01.001.csv](sch-cpu-nulls-20261016-01.001.csv), [sch-cpu-nulls-20261016-01.002.csv](sch-cpu-nulls-20261016-01.002.csv), [sch-cpu-nulls-20261016-01.003.csv](sch-cpu-nulls-20261016-01.003.csv), [sch-cpu-nulls-20261016-01.004.csv](sch-cpu-nulls-20261016-01.004.csv), [sch-cpu-nulls-20261016-01.005.csv](sch-cpu-nulls-20261016-01.005.csv), [sch-cpu-nulls-20261016-01.006.csv](sch-cpu-nulls-20261016-01.006.csv), [sch-cpu-nulls-20261016-01.007.csv](sch-cpu-nulls-20261016-01.007.csv).
