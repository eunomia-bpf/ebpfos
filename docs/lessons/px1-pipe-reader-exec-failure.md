# A failed exec attempt is not a call or file lifetime boundary

The [failed-exec prototype](../../experiments/proto/pipe-reader-exec-failure/README.md)
ran 24 native KVM cases: ring/linear objects, a missing pathname or unsupported
executable format, and reader close-on-exec flags set or cleared. Exec returned
`ENOENT` or `ENOEXEC` in child main while its sibling remained asleep in the
original read. Every descriptor flag and object identity remained intact.
All original reads later completed through their first entry with 32 matching
bytes, on the original TID, and zero interrupted waits.

The trap is treating entry into exec as permission to retire old calls or
close their files. These attempts returned before exec's point of no return;
the close-on-exec flag did not close the reader on failure. Removing its wait,
discarding its file, or restarting it merely because exec was attempted would
change the measured Linux behavior. A replacement runtime likewise needs a
commit boundary after which lifetime changes are actually authorized by the
source operation's outcome.

The native source makes that distinction. In
[alloc_bprm and search_binary_handler](../../kernel/fs/exec.c), pathname opening
or format recognition can fail before a new image commits. The
[ELF handler](../../kernel/fs/binfmt_elf.c) checks its magic before
`begin_new_exec`; the fixture has neither ELF magic nor a script interpreter
line. [begin_new_exec](../../kernel/fs/exec.c) sets `point_of_no_return` before
`de_thread` and later close-on-exec processing. The error path in `bprm_execve`
also makes failures past that point fatal rather than ordinary user-space
error returns. This experiment does not make a claim about those later failures
or rollback of all exec preparation effects.

Each worker actually returned to user space and was joined before final reader
close; release callbacks saw clean wait state and all 24 objects were freed.
Native module references retained the code. This bounded check executes no eBPF,
replaces no component and does not prove global code retirement. The
[analysis and CSV](../../experiments/proto/pipe-reader-exec-failure/analysis.md)
document raw output, timings and three console-message interleavings repaired
only in the parsing view.
