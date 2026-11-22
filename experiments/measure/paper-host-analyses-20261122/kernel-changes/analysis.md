# Kernel history: v7.1.8 to c6426300d8

Question: which kernel files changed, and which change the body of a C function Linux already has?

Setup: job1958/trial1795343842496661390 reads the one kernel repository using git diff/show without checkout. The shared component-composition C-span reader supplies definition spans. Body tokens discard comments and whitespace, preserve string/character literals, and exclude assignment-headed global initializers. Same file/name bodies are compared, including inline functions in headers. This reads source text; it does not preprocess configuration/macro expansions or prove semantic equivalence.

| Measure | Count |
|---|---:|
| Changed files |250|
| Modified existing files |122|
| Added files |128|
| Changed .c/.h files |232|
| Files with a changed existing C function body |60|
| Of these, .c translation units |55|
| Of these, headers |5|
| Changed existing file/function pairs |329|
| Added file/function names |772|
| Removed file/function names |6|

[All files](files.csv), [function names](functions.csv) and [per-file inventory](function-inventory.json) retain exact paths. Examples of existing body changes are syscall entry, x86 JIT, filesystem/native data handling, verifier and BTF routines. The table includes all architectures and test/tool source in this git range; it is not a count restricted to the configured x86 image. Added/removed names are source inventory changes, not additions to the measured denominator. A known identical-body rename is check_btf_line to bpf_check_btf_line and is kept apart in denominator attribution.

The first reader1955 included init_task's alignment-decorated global struct initializer as a function-like span. Its output and the first attribution1956 remain at raw/paper-host-before-initializer-correction-20261122. The corrected reader excludes such assignment heads; it does not change the kernel or a compiler. No first-reader counts are promoted here. Reader1958 returns0 with worker CC/LD/AR=0/0/0; no guest/build or paper edit.
