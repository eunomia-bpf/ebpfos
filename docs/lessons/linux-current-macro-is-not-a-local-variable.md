# Linux's current macro cannot name a local variable

The first host build of the
[memory-exchange prototype](../../experiments/proto/xchg-memory-implicit-lock/README.md)
used `current` for its local chain cursor. Linux's x86 header defines
`current` as `get_current()`, so the declaration became a conflicting
function declaration and cursor assignments were no longer lvalues. GCC
reported four errors, starting with a strict-prototype error and a conflict
with the existing task-pointer accessor. No module or KVM execution was
produced by that attempt.

The source was corrected to use `chain_value`. Kernel headers bring macro
names into every included translation unit; an ordinary-looking local name
can therefore change the parsed program. Inspect the actual macro expansion
when diagnostics describe a function declaration that the source never
intended. This is a host C toolchain fact, independent of verifier behavior.

The README analyzes `results/px3-xchg-memory-implicit-lock-20261010-01/`
and the subsequent run. Its
[adjacent CSV](../../experiments/proto/xchg-memory-implicit-lock/measurements.csv)
retains all four original error notices and the failed make command. Raw
retains the compressed original C/runner/Makefile, build log, commands and
frozen source headers. The defining header is
[asm/current.h](../../kernel/arch/x86/include/asm/current.h), also preserved
at the build's frozen `b809cfaaf37b` revision in the raw header archive.
