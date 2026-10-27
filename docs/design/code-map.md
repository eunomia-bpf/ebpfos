# Code map

| Area | Location | Owner | State |
|---|---|---|---|
| Journals, generations, retirement | `kernel/kernel/ebpfos/function_entries.c` | RT, V | current |
| Per-process and per-object views | `kernel/kernel/ebpfos/views.c` | RT | current; merge into one views module |
| Handle runtime (executor roots, bundles, epochs) | `executor_root.c`, `component_graph.c`, `core.c` | RT | superseded by journals; retire what current paths do not use |
| Program admission (map leases, sealing) | `admission.c` | RT | shared by views and KOperations; keep |
| KOperations | `koperation.c`, `fault_*`, `percpu_*`, `locked_*`, `buffer_*`, `rdmsr.c`, `wrmsr.c`, `sfence.c`, `user_access_window.c`, `irq_restore_if.c`, `invalid_opcode.c`, `pointer_tag.c` | P | current |
| Native boundary | `checked_dispatch.c`, `native_set.c`, `native_inline.c` | P | current |
| Compiler | `tools/componentizer`, `tools/componentizer/tests` | P; `effects/` U | current |
| Linker CLI and host runtime | `tools/rt.py`, `runtime/{link,process,native,measure,tests}`, `runtime/link/host` | RT, V | group into `runtime/link`, `runtime/process`, `runtime/native` and `runtime/measure` |
| Census and evaluation | `tools/eval/whole_image`, `tools/eval/binding_domains.py`, `tools/eval/change_study*.py`, `tools/eval/whole_image/*.py` | WK | move into `tools/eval` |
| Guests | `tools/kvm_guest.py` | WK | merge into one |

Every code move runs the frozen in-place lists (the 3,707 and 1,465 names) and loses nothing.

## Tools layout

| Area | Location | Target |
|---|---|---|
| Compiler | `tools/componentizer`, `tools/componentizer/tests` | tests move under `tools/componentizer/tests`; root passes move into subdirectories by stage (BTF, ABI, link) |
| Census, change study, evaluation | `tools/eval/whole_image`, `tools/eval/binding_domains.py`, `tools/eval/change_study*.py`, `tools/eval/evaluate_changes.py`, `tools/eval/native_change_study.py`, `tools/eval/stable_compatibility.py`, `tools/eval/whole_image/*.py` | `tools/eval` |
| Linker command and host runtime | `tools/rt.py`, `runtime/{link,process,native,measure,tests}` | `runtime/{link,process,native,measure,tests}` |
| Guests | `tools/kvm_guest.py` | one guest module |
| User interface | scripts and experiment directories | one library and one command (link, unlink, select for a process or object, status) over the existing kernel interface (journal descriptors, per-task and per-object views); experiments call the library, and no new kernel mechanism is needed for this |
