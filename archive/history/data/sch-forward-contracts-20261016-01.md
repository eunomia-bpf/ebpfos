# sch-forward-contracts-20261016-01

Recorded 2026-10-10 from `results/sch-forward-contracts-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/forward-contracts-20261016/analysis.md](../../archive/experiments/sch-file-link/forward-contracts-20261016/analysis.md):

> Raw: `results/sch-forward-contracts-20261016-01/`. The C++ argument classifier
> now recognizes guarded address equality and fixed embedded-member consumers.
> It reuses the existing source NULL-edge and enclosing-layout proofs, then
> composes the checked incoming requirement after native/provider binding.
> Every caller must supply the matching trusted object or NULL. This grants no
> loaded-pointer, lifetime, field-write or context fact. Explicit contracts,
> unknown offsets and escapes still refuse. Existing bounded-memory interfaces
> remain available to pointer-free consumers. Meaning and limits.

Recorded command/input/tool observations:

- `sch-forward-contracts-20261016-01/scan/cpu_core_flags/before-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `sch-forward-contracts-20261016-01/scan/cpu_core_flags/after-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `sch-forward-contracts-20261016-01/scan/__wake_up_pollfree/before-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `sch-forward-contracts-20261016-01/scan/lapic_next_deadline/before-ir.log.gz`: !5807 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5794, file: !2367, line: 1318, baseType: !783, size: 8, offset: 392)
- `sch-forward-contracts-20261016-01/scan/lapic_next_deadline/before-ir.log.gz`: !6360 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !886, file: !814, line: 100, baseType: !6361, size: 64, offset: 128)
- `sch-forward-contracts-20261016-01/after-attribution-switched_to_fair.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-forward-contracts-20261016-01/after4.so", "-passes=ebpfos-btf-native-object-arguments,verify", ".build/sch-forward-contracts-20261016-01/scan4/switched_to_fair/before.bc", "-o", ".build/sch-forward-contracts-20261016-01/attribution/after-switched_to_fair.bc"], "rc": 0}
- `sch-forward-contracts-20261016-01/build-after3.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "-I", "kernel/tools/lib", "-I", "kernel/tools/include", "-shared", "-fPIC", "-Wl,-z,defs", ".build/sch-forward-contracts-20261016-01/source/tools/componentizer/btf_type_pass.cpp", "-l:libbpf.so.1", "-lelf", "-lz", "-lzstd", "-o", ".build/sch-forward-contracts-20261016-01/after3.so"], "rc": 0}
- `sch-forward-contracts-20261016-01/final-replay-4191.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-forward-contracts-20261016-01/after4.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-forward-contracts-20261016-01/fresh/4191/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-forward-contracts-20261016-01/final-replay/4191.bc"], "rc": 0}
- `sch-forward-contracts-20261016-01/scan4/rcu_gpnum_ovf/after-ir.log.gz`: !11745 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !11737, file: !2961, line: 1318, baseType: !37, size: 8, offset: 392)
- `sch-forward-contracts-20261016-01/scan4/rcu_gpnum_ovf/after-ir.log.gz`: !11762 = !DIDerivedType(tag: DW_TAG_member, name: "verified", scope: !11757, file: !2961, line: 1787, baseType: !37, size: 1, offset: 25, flags: DIFlagBitField, extraData: i64 24)
- `sch-forward-contracts-20261016-01/scan4/rcu_gpnum_ovf/publication.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-forward-contracts-20261016-01/after4.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-forward-contracts-20261016-01/scan4/rcu_gpnum_ovf/before.bc", "-o", "/workspaces/repository/.build/sch-forward-contracts-20261016-01/scan4/rcu_gpnum_ovf/contracts.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17,389 regular files and read 12,957 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-forward-contracts-20261016-01/final-kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/final-kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/final-kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/final-kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/final-kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/final-kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-forward-contracts-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-forward-contracts-20261016-01.001.csv](sch-forward-contracts-20261016-01.001.csv), [sch-forward-contracts-20261016-01.002.csv](sch-forward-contracts-20261016-01.002.csv), [sch-forward-contracts-20261016-01.003.csv](sch-forward-contracts-20261016-01.003.csv), [sch-forward-contracts-20261016-01.004.csv](sch-forward-contracts-20261016-01.004.csv), [sch-forward-contracts-20261016-01.005.csv](sch-forward-contracts-20261016-01.005.csv), [sch-forward-contracts-20261016-01.006.csv](sch-forward-contracts-20261016-01.006.csv), [sch-forward-contracts-20261016-01.007.csv](sch-forward-contracts-20261016-01.007.csv), [sch-forward-contracts-20261016-01.008.csv](sch-forward-contracts-20261016-01.008.csv), [sch-forward-contracts-20261016-01.009.csv](sch-forward-contracts-20261016-01.009.csv), [sch-forward-contracts-20261016-01.010.csv](sch-forward-contracts-20261016-01.010.csv), [sch-forward-contracts-20261016-01.011.csv](sch-forward-contracts-20261016-01.011.csv), [sch-forward-contracts-20261016-01.012.csv](sch-forward-contracts-20261016-01.012.csv), [sch-forward-contracts-20261016-01.013.csv](sch-forward-contracts-20261016-01.013.csv), [sch-forward-contracts-20261016-01.014.csv](sch-forward-contracts-20261016-01.014.csv), [sch-forward-contracts-20261016-01.015.csv](sch-forward-contracts-20261016-01.015.csv), [sch-forward-contracts-20261016-01.016.csv](sch-forward-contracts-20261016-01.016.csv), [sch-forward-contracts-20261016-01.017.csv](sch-forward-contracts-20261016-01.017.csv), [sch-forward-contracts-20261016-01.018.csv](sch-forward-contracts-20261016-01.018.csv), [sch-forward-contracts-20261016-01.019.csv](sch-forward-contracts-20261016-01.019.csv), [sch-forward-contracts-20261016-01.020.csv](sch-forward-contracts-20261016-01.020.csv), [sch-forward-contracts-20261016-01.021.csv](sch-forward-contracts-20261016-01.021.csv), [sch-forward-contracts-20261016-01.022.csv](sch-forward-contracts-20261016-01.022.csv), [sch-forward-contracts-20261016-01.023.csv](sch-forward-contracts-20261016-01.023.csv), [sch-forward-contracts-20261016-01.024.csv](sch-forward-contracts-20261016-01.024.csv), [sch-forward-contracts-20261016-01.025.csv](sch-forward-contracts-20261016-01.025.csv), [sch-forward-contracts-20261016-01.026.csv](sch-forward-contracts-20261016-01.026.csv), [sch-forward-contracts-20261016-01.027.csv](sch-forward-contracts-20261016-01.027.csv), [sch-forward-contracts-20261016-01.028.csv](sch-forward-contracts-20261016-01.028.csv), [sch-forward-contracts-20261016-01.029.csv](sch-forward-contracts-20261016-01.029.csv), [sch-forward-contracts-20261016-01.030.csv](sch-forward-contracts-20261016-01.030.csv), [sch-forward-contracts-20261016-01.031.csv](sch-forward-contracts-20261016-01.031.csv), [sch-forward-contracts-20261016-01.032.csv](sch-forward-contracts-20261016-01.032.csv), [sch-forward-contracts-20261016-01.033.csv](sch-forward-contracts-20261016-01.033.csv), [sch-forward-contracts-20261016-01.034.csv](sch-forward-contracts-20261016-01.034.csv).
