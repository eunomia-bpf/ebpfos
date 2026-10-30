# Measurement command KVM control

Question: does the measurement command's comparison path preserve native/AOT
stdout and stderr parity in real KVM?

Setup: retained A2 native and AOT images from
`/workspaces/aotlink-inputs/census-pilot`, Linux 7.1.8 built with Clang/LLD
18.1.3. The A2 kernel reference is `a94c779a7a75f9880e62057507c436b729c6e8cf`;
the retained snapshot and image paths are described by the A2 recipe.
[Config](config.json) supplies one cycle, 2 GB guest RAM and four vCPUs.
The existing measurement `run_step` invokes the shared AOT boot command,
then `compare_stderr` checks the raw guest files. Raw commands include
`qemu-system-x86_64 -enable-kvm`; logs and outputs stay under
`results/measure-command-kvm-20261030/`.

| Workload | Stable stdout | Stderr |
|---|---|---|
| busybox | passed | passed |
| syscalls | passed | passed |
| page-faults | passed | passed |
| context-switches | passed | passed |

The complete comparison passed in 20.715 seconds. [Results](results.csv)
retain the verdicts and elapsed time. The 17 focused command/CLI controls
also pass; raw output is
`results/measure-development/command-controls-current.log`.

Limits: this reuses a previously linked A2 image. It exercises real guest
comparison and stderr handling, with one cycle and these workloads. It does
not exercise a fresh AOT link, establish current-image coverage, prove every
function's execution or supply live-replacement evidence. The current full
`make test` fails a separate private-holder publication control, recorded in
the [measurement validation](../2026-10-29/validation.json).

Conclusion: the comparison path works against retained native/AOT images in
KVM. M1 stays open for a successfully linked current AOT image and the full
required test check.
