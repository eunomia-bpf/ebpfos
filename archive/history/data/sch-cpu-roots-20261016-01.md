# sch-cpu-roots-20261016-01

Recorded 2026-10-10 from `results/sch-cpu-roots-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md](../../archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md):

> Two owned four-CPU/2GB KVM boots offer the exact preceding276 bindings plus the
> two core candidates. Both admit, link in place and restore277; `update_rq_clock`
> retains its different live CPU-address/offset-PHI expression and verifier refusal.
> Zero cold-link/controller errors; positive workload passes and forced workload
> failure restores the full set. All4174 entry-byte observations match.
> Arms, entry bytes. The other14 class members are
> host-preparation scope, not newly offered guest functions. Previous raw verdicts
> remain in `results/sch-cpu-roots-20261016-01/`.

Recorded command/input/tool observations:

- `sch-cpu-roots-20261016-01/typed-kernel-globals-build.log.gz`: 0.	Program arguments: /usr/lib/llvm-18/bin/clang -cc1 -triple x86_64-pc-linux-gnu -emit-obj -dumpdir /workspaces/repository/.build/sch-cpu-roots-20261016-01/typed-kernel-globals- -disable-free -clear-ast-before-backend -disable-llvm-verifier -discard-value-names -main-file-name typed_kernel_globals.cpp -mrelocation-model pic -pic-level 2 -pic-is-pie -mframe-pointer=none -fmath-errno -ffp-contract=on -fno-rounding-math -mconstructor-aliases -funwind-tables=2 -target-cpu x86-64 -tune-cpu generic -debugger-tuning=gdb -fdebug-compilati
- `sch-cpu-roots-20261016-01/typed-kernel-globals-build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sch-cpu-roots-20261016-01/after-kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-cpu-roots-20261016-01/storage-final-build.log.gz`: /workspaces/repository/.build/sch-cpu-roots-20261016-01/source/tools/componentizer/native_set/typed_kernel_globals.h:416:76: error: cannot initialize a parameter of type 'ConstPtrType' (aka 'const btf_type *') with an lvalue of type 'value_type' (aka 'unsigned int')
- `sch-cpu-roots-20261016-01/image-controls.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":0,"functions":[{"arguments":0,"checked_loop_branches":1,"function":"candidate","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `sch-cpu-roots-20261016-01/storage-final-build.log.gz`: {"argv": ["clang++-18", "-O2", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/source/tools/componentizer/native_set/kernel_global_storage_pass.cpp", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-fexceptions", "-I", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/project-headers/kernel/tools/lib", "-I", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/project-headers/kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs",
- `sch-cpu-roots-20261016-01/storage-final-build.log.gz`: In file included from /workspaces/repository/.build/sch-cpu-roots-20261016-01/source/tools/componentizer/native_set/kernel_global_storage_pass.cpp:2:
- `sch-cpu-roots-20261016-01/final/4012/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-cpu-roots-20261016-01/null-after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/final/4012/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/final/4012/component/component-null-uses-0.bc"], "rc": 0}
- `sch-cpu-roots-20261016-01/final/4012/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[{"callee":"cpupri_find_fitness","function":"find_lowest_rq","reason":"missing_compiled_body"}],"descriptor_calls":16,"functions":[{"arguments":1,"checked_loop_branches":1,"function":"find_lowest_rq","helper_calls":0,"internal_callees":["__ebpfos_read_32_a4_volatile","__ebpfos_read_64_a8"],"internal_direct_calls":2,"machine_calls":15,"native_direct_calls":7,"unresolved_calls":1},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_read_32_a4_volatile","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{
- `sch-cpu-roots-20261016-01/final/4012/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-cpu-roots-20261016-01/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/final/4012/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-cpu-roots-20261016-01/final/4012/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12,328 regular files and read 5,315 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-cpu-roots-20261016-01/image-controls-final.csv: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/image-controls-before.csv: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/image-controls.csv: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/after-kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/after-kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/after-kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/after-kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-roots-20261016-01/after-kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

21 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-cpu-roots-20261016-01.001.csv](sch-cpu-roots-20261016-01.001.csv), [sch-cpu-roots-20261016-01.002.csv](sch-cpu-roots-20261016-01.002.csv), [sch-cpu-roots-20261016-01.003.csv](sch-cpu-roots-20261016-01.003.csv), [sch-cpu-roots-20261016-01.004.csv](sch-cpu-roots-20261016-01.004.csv), [sch-cpu-roots-20261016-01.005.csv](sch-cpu-roots-20261016-01.005.csv), [sch-cpu-roots-20261016-01.006.csv](sch-cpu-roots-20261016-01.006.csv), [sch-cpu-roots-20261016-01.007.csv](sch-cpu-roots-20261016-01.007.csv), [sch-cpu-roots-20261016-01.008.csv](sch-cpu-roots-20261016-01.008.csv), [sch-cpu-roots-20261016-01.009.csv](sch-cpu-roots-20261016-01.009.csv), [sch-cpu-roots-20261016-01.010.csv](sch-cpu-roots-20261016-01.010.csv), [sch-cpu-roots-20261016-01.011.csv](sch-cpu-roots-20261016-01.011.csv), [sch-cpu-roots-20261016-01.012.csv](sch-cpu-roots-20261016-01.012.csv), [sch-cpu-roots-20261016-01.013.csv](sch-cpu-roots-20261016-01.013.csv), [sch-cpu-roots-20261016-01.014.csv](sch-cpu-roots-20261016-01.014.csv), [sch-cpu-roots-20261016-01.015.csv](sch-cpu-roots-20261016-01.015.csv), [sch-cpu-roots-20261016-01.016.csv](sch-cpu-roots-20261016-01.016.csv), [sch-cpu-roots-20261016-01.017.csv](sch-cpu-roots-20261016-01.017.csv), [sch-cpu-roots-20261016-01.018.csv](sch-cpu-roots-20261016-01.018.csv), [sch-cpu-roots-20261016-01.019.csv](sch-cpu-roots-20261016-01.019.csv).
