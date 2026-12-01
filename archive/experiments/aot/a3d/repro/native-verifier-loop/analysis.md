# Remove the verifier's bodyless metadata block

The ordinary rung1 retry failed in Native before Source, with exit1 after198.260
seconds. Clang reports `expected statement` at the closing brace of
`prepare_trusted_kernel` while building `kernel/bpf/verifier.o`. The retained
actual `verifier.i` establishes the input at that moment: removal of a refusal
body left an outer trusted-stack-size `if` containing a `for` with no statement.
This is a real C syntax failure, not a maintainer pause, resource failure or
verifier outcome. The earlier Native-sequence return-path repair compiled
successfully in this same retry.

Kernel fix `ff8a800de20571e40b0d2f5cdd7de7bebb854fca` removes only the four-line
empty if/comment/for block. No removed check is restored. A frozen standard Git
patch between the live pre-edit and post-edit bytes was committed through the
existing `owned_rows.commit_selected(..., patch_edits=...)` implementation.
The kernel file contained other workstreams' large dirty changes; those remain dirty,
and are absent from this four-line commit. The kernel commit was pushed normally
before the parent records its exact gitlink.

The real failed `kernel/bpf/verifier.o` Kbuild target then passed with the retained
Native KCFLAGS, source/frontend capture and `-Werror` still active. It selected the
ordinary invocation's own maintained encoder using `PAHOLE_BINARY`. The recorded
argv, exit0 and full log are under `results/repro-rung1/native-verifier-loop`.
The original normal command's Native log, stdout and failed status were archived
before retry; this is not a synthetic parser fixture.

## Draft attribution and limits

`foreign-verifier-draft-before.patch.gz` records the observed foreign verifier
changes immediately before the owned edit, against the then-current kernel HEAD
identified in `draft-cohort.json`. `owned-kernel.patch` contains only the repair.
The focused build used that live file plus the owned repair. The separately
archived actual preprocessed inputs `verifier-before.i.gz` and
`verifier-after.i.gz` show what each Clang frontend consumed. The after-draft
archive records the later worktree observation. These do not claim an immutable
snapshot of every kernel source/header during the shared build, nor prove every
inactive branch of an observed draft contributed executed behavior. No foreign
file was restored, stashed or staged into the repair.

This proves the actual C compilation barrier is repaired. It does not establish
kernel boot, completed Source, or A/B verdicts. The ordinary existing rung command
was retried incrementally with `--jobs8`, without a blind `--resume` shortcut,
after observing24GiB available. Its terminal A/B remains the acceptance target.
Root-main evidence publication is pending the maintainer-owned conflict in four
protected foreign staged files; this workstream does not edit or resolve those files.
