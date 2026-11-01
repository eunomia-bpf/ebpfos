# Publish rebuilt backends without mutating retained tools

## Question

Can the existing upstream BPF backend builder publish a new executable while
preserving hardlinked compiler profiles already selected by active A/B runs?

## Setup

The Native49 frame-address repair exposed a packaging failure in the backend
publisher. `build-native-backend.sh` copied its result directly over the output
path. That output shared an inode with the retained VERIFIER, COMPILER and
IMAGE profiles. A rebuild changed their bytes from the first frame candidate
to the next candidate while the all-body binding continuation was active.
IMAGE retains the observed identities and safe cancellation at
`results/rung1-minimal/native49-frame-memory/backend-mutated.json`.
Neither interrupted binding nor this mutation is classified as a native/JIT
emission refusal. The frame repair itself is a separate unfinished change.

The existing builder now copies into a fresh file beside its output and
renames that file over the output directory entry. Executable mode is
preserved. Existing hardlinks retain the old inode and bytes. Failed copy or
rename removes the temporary file and preserves the original command status.
No compiler pipeline, identity gate, runtime check or publication scheduler
is added.

The existing retained-tool unit item is extended rather than adding an item.
It invokes the real `tools/compiler.py whole-kernel build-native-backend`
command with a successful CMake stub and a runnable script as its build result.
It checks the rebuilt output, the previously pinned tool and cross-filesystem
retention. The old script fails because the pinned tool now runs the new bytes.

A real Linux 7.1.8+ #49 KVM guest executes the exact old and repaired publisher
scripts against separate guest-local tool files. Both source tools are runnable
shell scripts; CMake and llvm-config discovery are stubbed so the test covers
file publication independently of LLVM compilation. The guest runs the new
output and the earlier hardlink, removes the build input, then runs the retained
tool again. It uses the unchanged matching Native49 image, host CPU and 2048
MiB; available memory satisfies the repository requirement before launch.
[config.json](config.json) retains the commands, scripts and exact scope.

## Results

| Check | Result | Raw evidence |
|---|---|---|
| Active A/B backend rebuild with shared output inode | Retained profiles changed in place; IMAGE cancelled its incomplete binding safely | `results/rung1-minimal/native49-frame-memory/backend-mutated.json` |
| Extended existing unit with old publisher | Expected failure: previous tool runs rebuilt bytes | `results/asm/backend-publication-before-unit.log` |
| Current related re-emission unit module | Pass; retained tool remains runnable with its original bytes | `results/asm/backend-publication-unit.log` |
| Real KVM old publisher | Reproduces the previous-tool overwrite | `results/asm/backend-publication-kvm/run/frozen-before.stdout.gz` |
| Real KVM repaired publisher | New output runs new bytes; earlier tool runs old bytes, including after build input removal | Same guest, `frozen-after.stdout.gz`, `current-after.stdout.gz`, `retired-after.stdout.gz` |

[results.csv](results.csv) preserves the verdicts. The actual publisher source
runs in both controls; compiler build/discovery steps are deliberately stubs.

## Limits

This establishes file-publication behavior, not LLVM compilation correctness,
BPF execution, fixed register pressure or a repaired AOT boot. It does not
repair snapshots already overwritten by the earlier writer. Other callers
that overwrite a retained inode directly still need the same replacement
discipline. Atomic replacement protects retained links and readers; no crash
persistence or cross-process publisher ordering claim is made.

## Conclusion

Backend rebuilds now replace the output inode, so already selected hardlinked
profiles keep their original bytes and executable mode. Focused host and real
KVM controls pass. The final frame-address backend still needs its broader
native-sequence controls before IMAGE resumes the retained full export and
AOT boot continuation with a versioned producer.
