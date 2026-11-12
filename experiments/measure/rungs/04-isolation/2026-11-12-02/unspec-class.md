# The helper `bpf_unspec#0` class: 11,159 trusted definitions, by the opcode that forces the native sequence

A definition lands in this class when its body carries a native sequence (inline assembly)
that the loader substitutes, and the substitute needs the `bpf_unspec` pseudo helper, which a
tracing program type may not call. Each definition below is counted once, by the privileged or
trap opcode its own exported object contains. Read from the retained objects; nothing was
compiled, verified or booted. One definition can carry several markers, so the rows below overlap and the total is the count of definitions.

| Markers in the body | Definitions |
|---|---:|
| per-CPU %gs access | 4197 |
| none of these markers | 2434 |
| WARN/BUG trap (int3) | 2098 |
| per-CPU %gs access; WARN/BUG trap (int3) | 1911 |
| per-CPU %gs access; cli/sti | 158 |
| cli/sti | 65 |
| per-CPU %gs access; WARN/BUG trap (int3); wrmsr/rdmsr | 52 |
| WARN/BUG trap (int3); wrmsr/rdmsr | 51 |
| per-CPU %gs access; WARN/BUG trap (int3); cli/sti | 51 |
| cpuid | 28 |
| WARN/BUG trap (int3); rdtsc | 23 |
| WARN/BUG trap (int3); cli/sti | 13 |
| rdtsc | 11 |
| lgdt/lidt | 10 |
| WARN/BUG trap (int3); cpuid | 10 |
| per-CPU %gs access; rdtsc | 9 |
| WARN/BUG trap (int3); cpuid; wrmsr/rdmsr | 7 |
| per-CPU %gs access; WARN/BUG trap (int3); cli/sti; wrmsr/rdmsr | 7 |
| per-CPU %gs access; cpuid | 4 |
| per-CPU %gs access; WARN/BUG trap (int3); cpuid; wrmsr/rdmsr | 4 |
| per-CPU %gs access; cli/sti; cpuid | 3 |
| per-CPU %gs access; WARN/BUG trap (int3); cli/sti; wrmsr/rdmsr; lgdt/lidt | 2 |
| WARN/BUG trap (int3); cli/sti; wrmsr/rdmsr | 1 |
| per-CPU %gs access; WARN/BUG trap (int3); cli/sti; cpuid; wrmsr/rdmsr | 1 |
| wrmsr/rdmsr | 1 |
| cli/sti; rdtsc; cpuid | 1 |
| per-CPU %gs access; lgdt/lidt | 1 |
| cli/sti; cpuid | 1 |
| per-CPU %gs access; WARN/BUG trap (int3); rdtsc | 1 |
| invlpg | 1 |
| per-CPU %gs access; cli/sti; rdtsc | 1 |
| per-CPU %gs access; WARN/BUG trap (int3); cpuid | 1 |
| WARN/BUG trap (int3); rdtsc; wrmsr/rdmsr | 1 |
| **total** | **11159** |

