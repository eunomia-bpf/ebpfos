# Closed time arithmetic — 2026-10-07

The transitional removal remains delivered (`a2df0567`, clean kernel
`e5604910b`). This step proves the
[field-write/aggregate design](../../docs/idioms/kernel-writes.md) on
`timespec64_add_safe`, `ns_to_timespec64` and the complete original
`set_normalized_timespec64` callee. No native binding, entry helper, kernel
change or rollout is introduced.

## Generic compiler placement

Source x86 LLVM returns small records in registers and flattens their by-value
arguments. The BPF frontend chooses a different aggregate ABI. Preserve the
source LLVM call types inside the component; ordinary `InlineFunction` removes
local aggregate-return interfaces while retaining every source body operation.
The C++ [subprogram pass](../../tools/componentizer/component_link/register_results.h)
selects exact direct calls only, with local/non-variadic/non-noinline definitions
and an acyclic defined direct LLVM callee graph. Escaping/public interfaces,
indirect/missing callees, recursion, incompatible call types and musttail calls
remain unsupported. Inline assembly stays and still requires instruction
lifting and dependency resolution. This is not a general cross-component
by-value ABI converter.

Source debug scopes survive, and original field/range/global write declarations
stay on cloned writes with their function identity. Existing nested declarations
are preserved. No result buffer, extra object, inferred bounds/ownership,
source guard or alternative implementation is created. Standard LLVM inlining
preserves instruction effects and ordering; it neither edits BPF bytecode nor
changes verifier rules. The source-ABI test driver is also compiled LLVM code;
it supplies no entry or adapter for native Linux callers. The separate native
oracle retains original aggregate calls and original assembly.

## Results and controls

| Object / caller context | BPF compilation | Admitted source bodies | Running source bodies | Differential evidence |
| --- | --- | ---: | ---: | --- |
| Same stack caller, register-call placement disabled | Fails: aggregate returns unsupported | Not attempted | 0 | No BPF execution |
| Register calls inlined, earlier map-backed operands | 3 bodies compiled | 0 | 0 | 1,024 native cases; no BPF cases |
| Register calls inlined, caller-owned stack operands | 3 bodies compiled | 3 | 3 | 1,024 paired cases / 0 differences |

The baseline compiler diagnoses `aggregate returns are not supported` in both
new source functions and `only small returns supported` at their call sites.
Its ordinary internalization/stack-placement pipeline is otherwise the same.
This identifies the actual codegen barrier removed by the new generic pass.

The earlier map-backed caller instead compiles the complete object but loses
nanosecond bounds on field reload. The original normalization loop hits
`BPF program is too large. Processed 1000001 insn`; limit remains 1,000,000,
states 4/10,012/10,012. It is retained as a rejected control. Caller-owned stack
admission does not repair that context or establish general shared-field ranges.
Neither source loops nor source normalization/saturation branches were deleted.

Final fresh canonical admission: **650 analyzed instructions**, unchanged limit
1,000,000; max states per instruction 1, total/peak states 25/25. The execution
bed reports **two JIT subprograms / 1,962 bytes**: driver plus original
normalizer. The loaded program has FUNC BTF for both. Its source instruction
scopes retain `timespec64_add_safe` (16 instructions) and `ns_to_timespec64`
(42), plus the already source-inlined division helper. The two new bodies are
admitted inside the containing driver, not as independent JIT functions.
The original six write records remain: two exact `timespec64` member writes
and four private stack writes/initializations.

**Two new bodies move completed U compiled/admitted/running coverage 52→54**,
private write/consumer coverage 48→50; the normalizer repeats. U includes two
previous inlined queue diagnostics. M2 currently publishes **73/21,462**; these
two configured-image source admissions await its join. No traced-root credit,
complete subsystem, shared ownership, switching admission or boot is inferred.

## Caller and observations

Separate native and BPF arms run in real four-vCPU KVM. The driver owns one
64-byte frame containing guards and all three original time records, and
observes every byte plus input seconds/nanoseconds and final scalar fields.
One selection constructs positive normalized operands through the original
normalizer, then calls the original safe-add export. It covers carry and
saturation at TIME64_MAX, zero seconds, large valid sums and overflowing sums.
The second selection uses original nanosecond conversion exports on positive,
negative, zero, ±1, second boundaries, S64_MAX and S64_MIN inputs. No negative
operand is passed to the safe-add API, whose source requires positive normalized
operands. Two selections × 512 seeds produce **1,024 full-state matches**.
This is bounded evidence in that private caller context, not universal
functional equivalence or independently callable argument-range contracts.

Host: **12 register-result controls**, including an actually transformed
aggregate/counter-effect IR pair with 1,024 native pre/post comparisons;
**eight existing stack-borrow controls** and **279 current M2 tests** pass.
The plugin and closure build pass. Host diagnostics are not KVM admissions.

## Evidence and reproduction

Canonical Linux `2d3e88d9f`, LLVM18.1.3, saved matching IR/BTF/config/image at
`/workspaces/canonical/20261006-2d3e88d9f/`; the overwritten `vmlinux` ELF is not
used. The unchanged stock verifier SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Execution bed: clean upstream Linux 7.1.8 pin
`e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support; image SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Fresh canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Exact final object SHA256
`7cbe477837be71cd61d23cb1084f1450b003bb301b1fc75cecd0f46631748a2c`.

Raw: `results/u-timespec-arithmetic-closures-20261007.tar.gz`, **86 files /
5,060,093 payload bytes**, SHA256
`b4312204e0b225825ac3e3dea6a7726f471616fbc31193f66dab78fd9c63c1b8`.
All archived files were byte-checked before removing the expanded run.
Commands, producer/artifact hashes, write tables, source-scope membership,
compiler failures, rejected-map guest and all final guest outputs are included.
Original source/oracle IR, final IR/object, baseline IR and actual producers/
runners remain under `.build/u-timespec-arithmetic-closures/`; rejected-map
final/object remain under its `map-operands-control/`. Pruned **101,869,167**
redundant build bytes. Deleted Python producer presence remains **0/82**.

```sh
python3 experiments/u-imports/run-write-closures.py \
  --pilot timespecarith --source-abi-driver \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-timespec-arithmetic-closures \
  --results results/u-timespec-arithmetic-closures-20261007
```

General shared write authority and complete lock/allocator/owned-reference
producer-consumer closures remain open. No per-function lowering cases are used.
