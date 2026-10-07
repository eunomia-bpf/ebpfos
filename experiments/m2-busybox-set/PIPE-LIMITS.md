# Two original pipe-limit source closures

The smallest structurally closed pipe entry graphs in [MILESTONE.md](MILESTONE.md)
are `too_many_pipe_buffers_soft` and `too_many_pipe_buffers_hard`. Each is a
singleton original-source closure. Both now compile and pass the stock verifier
in a private fixture, with their original scalar globals linked into the same
object. Neither is in the pinned BusyBox execution trace. This completes two
scoped source-body proofs, not the pipe subsystem.

## Selection and execution

Input is the original Linux `2d3e88d9f` LLVM18.1.3 linked IR and saved raw BTF
from [canonical.json](canonical.json). The retained C++ extractor records both
source graphs and keeps both roots as subprograms. Explicit LLVM extraction
retains `pipe_user_pages_soft` and `pipe_user_pages_hard`; their source
definitions are not replaced by fixture definitions or native imports.
The MC pass lifts zero instructions. No compiler lowering, kernel or verifier
change was needed. The fixture is [pipe_limits_driver.c](pipe_limits_driver.c).

Separate **four-vCPU native and eBPF KVM guests match 2,048 returns and 2,048
forty-word post-states, with zero differences**: 1,024 cases per source helper.
The matrix uses every power-of-two shift, complementary limits, disabled zero,
the maximum unsigned value, 32-bit boundaries, equality and immediately adjacent
usage values. The other source global is set to the complementary value, so
silently reading the wrong limit cannot match. The native oracle independently
checks `limit != 0 && usage > limit` and that both globals are unchanged.
The output retains all forty words, including unused zero words.

The exact same object passes a fresh **canonical four-vCPU stock load**:
**340 analyzed instructions**, unchanged **1,000,000** limit, maximum states
per instruction 1 / total states 17 / peak states 17. The loaded program's
actual BTF bodies are `pipe_limits_driver`, `too_many_pipe_buffers_soft` and
`too_many_pipe_buffers_hard`. The source graph, bitcode and declarations
reproduce byte-for-byte from the matching saved IR/raw BTF. The overwritten
canonical ELF is not used or re-pinned.

Differential execution uses the separately recorded Linux `e5604910b` image
with NET/test-run support, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both retain stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.

## Limits and diagnostics

The fixture owns the object-local global storage and invokes the helpers
sequentially. This does not establish shared sysctl update ordering, live pipe
accounting, allocation, permission checks, user copies, waiting, concurrent
operations or safe component switching. No general global/field-write idiom
is marked handled. These two independent leaf proofs cannot be subtracted as
admissions in an untested pipe caller. Native Linux executes separately as
the differential oracle; no source call is substituted into native Linux.

Two host/fixture diagnostics remain in the raw archive. Initially BusyBox lost
its executable mode during copying, so the guest failed before source execution
with `/init` error -13; preserving file mode fixed it. A larger serial-output
matrix was interrupted by the host before completion, and receives no execution
credit. The completed matrix above retains the unsigned boundaries. Neither
diagnostic is attributed to a source compilation or verifier rejection.

## Reproduction and raw results

`run-source-closure.py` only orchestrates the retained C++ extractor, LLVM/MC
and ABI passes, a C fixture and C loader. It generates no source bodies or
product entries. `--image-source` supplies the image's recorded build metadata;
the current checkout revision is not inferred to have built a cached image.

```sh
python3 experiments/m2-busybox-set/run-source-closure.py \
  --root too_many_pipe_buffers_soft --root too_many_pipe_buffers_hard \
  --source-global pipe_user_pages_soft --source-global pipe_user_pages_hard \
  --fixture experiments/m2-busybox-set/pipe_limits_driver.c \
  --entry pipe_limits_driver --cases 1024 --cases 1024 --state \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --image-source <recorded-image-source.json> --out results/<run>
python3 experiments/m2-busybox-set/load-closure.py \
  --object results/<run>/closure.o --out results/<canonical-load>
```

Raw logs, exact object/IR, source tools, declarations, image metadata and
diagnostics: `results/m2-pipe-limit-closures-20261007.tar.gz`, SHA256
`971c27611c308ef0c806d247be39f3b1dc77523ca14ed8fe2f51a79c92985184`.
Fresh canonical admission: `results/m2-pipe-limit-canonical-load-20261007.tar.gz`,
SHA256 `13528d86cfd575ed253a225fe844b41ced76e1ffda3ce80cf3938c7827cc2c36`.
Source replay: `results/m2-pipe-limit-source-replay-20261007.tar.gz`.
Full closure/idiom/milestone join: `results/m2-pipe-limit-round-20261007.tar.gz`.
Every payload was compared before expanded outputs were removed.
