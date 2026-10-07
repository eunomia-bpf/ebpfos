# Caller-owned RTC aggregate result — 2026-10-07

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 wrapper and its
entire direct-call closure compile, pass the stock verifier and run together:

| Original source body | Compiled | Stock admitted | Running | New distinct U body |
| --- | ---: | ---: | ---: | ---: |
| `rtc_ktime_to_tm` | 1 | 1 | 1 | 1 |
| `rtc_time64_to_tm` | 1 | 1 | 1 | 0 |

Clang already represents the structure return as `void(result *, nanoseconds)`
with a hidden `sret` argument. The new C++ rule retains that pointer and every
body instruction, removes the target-specific ABI marker, and describes the
actual pointer/void signature in emitted defined-function BTF/debug types.
Source formal argument numbers shift by one; source locations stay. Both
compiled callers and callees use that explicit ABI. The same preparation is
used for the separately executed native oracle; no native entry adapter runs
in the BPF arm.

The write analysis maps result argument zero to the source return record.
Saved matching-image BTF omits this wrapper's FUNC record. A narrow fallback
selects its unique complete `rtc_time` record only when source debug record
name, size, integer field names, signedness, offsets and widths agree with BTF
and the LLVM storage layout. No other pointer argument receives a contract
without its source prototype. Ambiguous, signed-mismatched, nested or pointer
records are refused by this fallback. Coerced aggregate returns and general
by-value arguments remain unsupported. See the [design and soundness
argument](../../docs/idioms/kernel-writes.md#caller-owned-aggregate-return-storage).

The source graph contains exactly two definitions and the wrapper-to-calendar
call. The final graph adds the fixture and its two source calls. There are
**zero external source implementations or undefined object symbols** and no
external data dependency. Original wrapper zeroing and all nine calendar
stores remain: eighteen scalar field records at their physical argument
positions. The existing arithmetic lifter reports `changed=4 unmapped=0`.

The compiled owner supplies private, aligned, 36-byte result storage. It calls
the wrapper, then independently computes a nanosecond ceiling using unsigned
magnitude and calls the original calendar export into another private object.
It compares all nine fields, surrounding guards, four bytes of padding and
the answer's sentinel tail. Those checks are fixture observations, not runtime
guards inserted into the source functions. Source division and branches stay.

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Inputs cover all twelve months, calendar years
1677–2262, negative sub-seconds, exact second boundaries, leap/century
boundaries and signed nanosecond extremes `LONG_MIN`/`LONG_MAX`.
Fresh stock admission of the exact object in the canonical four-vCPU image
analyzes **6,018 instructions**, with the unchanged **1,000,000 limit**;
max states 9 / total 232 / peak 119. Actual loaded BTF retains both original
source bodies and driver: **three JIT subprograms, 1,646 JIT bytes**.

Failures are preserved in the archive. The initial prototype-only rule stopped
at the missing source FUNC. A later fixture used signed division unsupported
by BPF codegen; its independent ceiling calculation now uses unsigned
magnitude. The third attempt admitted and ran but compared hexadecimal native
output with decimal BPF output: numeric decoding found 1,024 equal pairs,
while raw text differed. The final run uses decimal in both arms and performs
fresh canonical admission plus both execution guests; raw CASE lines match.

Execution uses the separate `e5604910b` NET/test-run bed; canonical admission
uses its NET=n source image. The overwritten canonical ELF is not used:
source IR/config/maps and saved raw BTF remain the recorded inputs.
No kernel change, native import, argument helper or substitution is involved.
This proves the tested private result protocol, not shared RTC authority,
hardware/clock behavior, general allocation or ownership transfer, locking,
arbitrary entry contexts, switching or all-eBPF boot.

All **74 write-contract host controls** pass, including aggregate layout and
signedness refusals, shifted ordinary pointer arguments, native explicit-ABI
execution and normal BPF codegen. ELF/entrypoint checks, the 100,000-call
runtime reference model and **183 M2 working-checkout host tests** pass.
Removed Python producers remain absent (0/82). U's distinct scoped
compiled/admitted/running bodies move **31→32 (+1 each)**; the write subset
moves **27→28**. M2's latest published set remains **50/21,462** (`995c0717`)
pending its join of this wrapper. The wrapper is a configured symbol, absent
from the historical BusyBox trace. Complete subsystem/switching admissions
remain zero.

Raw: `results/u-rtc-return-closures-20261007.tar.gz`, **144 byte-verified
files, 689,790 payload bytes**, SHA-256
`a71ff9aa404bf6a116d37afc28977becb30b80caa5cb67a9e9801aab7e821455`.
Cited source/final bitcode, exact object, layout header and binaries stay in
`.build/u-rtc-return-closures/`; the object SHA-256 is
`a593350e708bfe53d90d7b76ec4fa695c20a9d05e4123242509cc0d0c0d747ab`.
Redundant own intermediate outputs and expanded raw logs are removed only
after their hashes and byte-for-byte archive readback have been checked.

Reproduce (the measured run reused the prior RTC pilot's current C++ linker;
its binary and source identities are recorded in the archive):

```sh
mkdir -p .build/u-rtc-return-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-rtc-return-closures/component-link \
  .build/u-rtc-return-closures/subprograms.so
python3 experiments/u-imports/run-write-closures.py --pilot rtcreturn \
  --source-linker .build/u-rtc-return-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-rtc-return-closures \
  --results results/u-rtc-return-closures-20261007
```
