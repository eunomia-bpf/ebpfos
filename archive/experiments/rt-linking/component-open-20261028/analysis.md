# Select operations tables before file creation callbacks

The existing component library and `rt components` command could load, bind
and update a file table successfully while Linux still called its original
`.open` method. `do_dentry_open` resolved selection only after that callback;
an error returned before resolution. The baseline KVM run reproduces all five
ignored selections, including a selected method intended to turn an original
error into a successful open. This is a binding failure, not a compiler or
verifier admission failure.

The generic repair resolves the table before the initial `.open` callback and
inside Linux's `replace_fops` operation before a delegated callback. A repeated
resolution keeps an unchanged selected table; a changed table acquires its new
map and releases the previous map. Existing stack-checked retirement retains
running code. The helper is exported because loadable modules use
`replace_fops`. The final resolution at the end of `do_dentry_open` remains.
There is no new method-body check, per-call selection or handwritten table
interface. BTF supplies `file_operations` and its `.open` slot (13).

Raw execution is retained in `results/rt-component-open-20261028-01/`.
`baseline02` passes 18 checks and ten observations but records zero effective
selected opens and zero observed JIT calls. `candidate02` passes the same 18
checks and ten observations, with five effective selections and four observed
JIT calls. The successful-open version is an additional distinct-result
control, without its own observer. Controls cover the real Linux
`bad_file_ops` table, complete table update and detach, a direct fixture table,
creator-cgroup selection, a staged native proxy that delegates through
`replace_fops`, and an unselected peer. Unmount and module removal succeed.
The scalar replacement bodies are deliberately different controls, not
compiled versions of the Linux source.

The file regression (`file01`) retains 53 checks, 27 observations and 40 JIT
calls. The inode regression (`inode01`) retains 58 checks, 32 observations and
46 JIT calls. Both use modules rebuilt against the candidate headers and both
remove successfully. These are bounded execution and reference-cleanup
controls, not a proof of arbitrary concurrent replacement or ownership.

All attempts are retained. `baseline01` fails at load with EPROTOTYPE because
the first control object lacked the named member subprogram required by the
existing component ABI reader; the corrected object supplies that member.
A host command used unavailable `python` instead of `python3`, so
`candidate01` accidentally runs the old fixture with the new image. Its
initial and direct selections work, but delegation fails because the module
still contains the old inline `replace_fops`; cleanup after the aborted
controller also leaves pinned resources and fails module removal. The fixture
is rebuilt with `python3` before `candidate02`. This failure establishes a
real rebuild requirement for modules containing this macro. It is not counted
as a passing candidate. There are six KVM starts in this step: two baseline,
two candidate and two regression runs.

One guarded, two-job kernel build/link succeeds with Clang 18, pahole 1.31 and
one linker thread. The log retains the compiler's cleanup/context warnings.
The paired images use the previous inode-test source cohort, with only the
three-file repair applied to the candidate. They are not a full build of the
current moving kernel branch. Source snapshots, the exact patch, build
commands, input hashes and both BTF dumps are retained in the raw directory;
`config.json`, `source.csv` and `inputs.csv` identify them. Kernel publication
is recorded in `kernel-publication.csv`.

`frozen-names.csv` compares both frozen lists against actual native BTF in
both images: 3,693 of 3,707 old names and 1,996 of 1,997 current names are
present before and after, with zero losses or gains. The 14/one absent names
were already absent in this image cohort. This is native binding-name
continuity, not BPF body admission. The canonical component catalog contains
100 file tables with an open method (77 distinct methods); the network cohort
contains 101 (78 methods). These counts in `coverage.csv` describe the class's
potential scope, not tested admissions or replaceable components.

This fixes creation through `do_dentry_open` and delegation through
`replace_fops`. Direct assignments to `f_op` in other code, including delegation
that bypasses that macro and later changes to live files, remain outside this
repair. Source/shared-type checks, owned layouts, complete inline entry
coverage, nested tables and scheduler-class bindings remain unfinished.
No Linux-source BPF function is admitted here and zero Linux components are
newly declared replaceable. The libbpf library and single command remain the
user interface.
