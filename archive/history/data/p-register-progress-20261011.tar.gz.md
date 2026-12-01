# p-register-progress-20261011.tar.gz

Recorded 2026-10-10 from `results/p-register-progress-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/register-progress-20261011.md](../../../experiments/p-asm-files/register-progress-20261011.md):

> Counts, assembly bodies,
> scoped compiler/load verdicts and
> paired observations cite
> `results/p-register-progress-20261011/`, compressed as
> `results/p-register-progress-20261011.tar.gz`. LLVM 18.1.3; canonical stock
> admission/native Linux 7.1.8 #10; execution/scoped-load Linux 7.1.8 #2,
> the retained locked-XOR image. Configuration and verifier limits unchanged.

Recorded command/input/tool observations:

- `p-register-progress-20261011/build-commands.txt`: clang++-18 -std=c++17 -O1 -fPIC -shared -DEBPFOS_ASM_BATCH_PLUGIN .build/p-register-progress-20261011/snapshot/componentizer/plan/asm_file_batch.cpp -o .build/p-register-progress-20261011/batch-final.so $(llvm-config-18 --cxxflags --ldflags --system-libs --libs all)
- `p-register-progress-20261011/build-commands.txt`: clang++-18 -std=c++17 -O1 -fPIC -shared .build/p-register-progress-20261011/snapshot/componentizer/plan/x86_ir_pass.cpp -o .build/p-register-progress-20261011/assembly.so $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core analysis passes mc mcparser x86 transformutils)

Observed results (source statements, including failed attempts):

- `p-register-progress-20261011/register-progress-20261011.md`: | Prove pointer + remaining = entry pointer + entry count over matched SSA edges; return the count and rebuild the pointer with a typed GEP. A narrowed tail needs both upper-bit and non-underflow proofs. | **0 originals admitted; 1 auxiliary newly compiled:** `rep_stos_alternative`, aggregate-return failure → **169 instructions** in WK's saved pipeline. Its actual KVM load stops before checking the body at an unknown-size pointer prototype. WK admission pending. | **1,024/1,024 separate native/eBPF KVM matches**, canonical stock family admission; nine progress controls and six related host methods pass. |
- `p-register-progress-20261011/register-progress-20261011.md`: The failed CSV publication check and original files are retained; LF records
- `p-register-progress-20261011/register-progress-20261011.md`: | Rule | Functions newly admitted | Differential test |
- `p-register-progress-20261011/inline-host.log`: FAILED (failures=1)
- `p-register-progress-20261011/scoped-check.log`: {'arm': 'before', 'function': 'rep_stos_alternative', 'compiled': False, 'stage': 'codegen', 'message': 'error: /workspaces/repository/kernel/arch/x86/lib/clear_page_64.S:46:0: in function rep_stos_alternative { i64, ptr } (i32, i64, ptr): aggregate returns are not supported', 'instructions': None}
- `p-register-progress-20261011/build-commands.txt`: clang++-18 -std=c++17 -O1 -fPIC -shared .build/p-register-progress-20261011/snapshot/componentizer/plan/x86_ir_pass.cpp -o .build/p-register-progress-20261011/assembly.so $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core analysis passes mc mcparser x86 transformutils)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,166 regular files and read 138 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-register-progress-20261011/compiler-snapshot/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/compiler-snapshot/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/publication-before/register-progress-20261011.cases.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/publication-before/register-progress-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/register-progress-20261011.cases.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/register-progress-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-register-progress-20261011/scoped-check.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-register-progress-20261011.tar.gz.001.csv](p-register-progress-20261011.tar.gz.001.csv), [p-register-progress-20261011.tar.gz.002.csv](p-register-progress-20261011.tar.gz.002.csv), [p-register-progress-20261011.tar.gz.003.csv](p-register-progress-20261011.tar.gz.003.csv).
