# Private RTC constructor/consumer closure — 2026-10-07

Three original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile,
pass the stock verifier and run together in a compiled private caller:

| Original body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `rtc_time64_to_tm` | 1 | 1 | 1 |
| `rtc_tm_to_time64` | 1 | 1 | 1 |
| `rtc_valid_tm` | 1 | 1 | 1 |

The source graph has three definitions and no remaining callee, indirect or
assembly dependencies. LTO-inlined calendar helpers remain inside the bodies.
The existing C++ component linker follows their IR operands to retain the
original twelve-byte `rtc_days_in_month` initializer. The read-only C++ body
report now lists retained data definitions; ordinary LLVM extraction selects
those initializers and bodies. Python reads only these reports and orchestrates
the C++/LLVM tools. It produces no source, IR or object repair.

The write analysis records all nine complete four-byte `rtc_time` fields.
The existing arithmetic lifter reports `changed=4 unmapped=0`. Original
stores, validator branches, table accesses and signatures remain; no
per-function lowering or native effect service is introduced. The exact
source BTF declaration is 36 bytes. The caller owns that unpublished object,
constructs it through the original conversion export, then invokes the
original inverse conversion and validator on the same allocation.

Separate **four-vCPU native and eBPF KVM guests match 1,024 paired cases,
zero differences**. Cases exercise all twelve months, epoch zero/-1,
2000's leap-day boundary, the non-leap centuries 1900/2100, and the final
second of year 9999. Round trips and validation are checked, including eight
deliberately invalid field cases. Every calendar byte, guard, surrounding
padding and answer sentinel tail is retained in the comparison. The source
validator's table-index check remains in the admitted code.

The exact object also passes fresh admission in the canonical four-vCPU
image: **2,949 analyzed instructions**, unchanged **1,000,000 limit**;
max states 8 / total 152 / peak 115. Actual loaded BTF retains the three
source bodies and driver: **four JIT subprograms, 1,858 JIT bytes**.
The final graph has four compiled driver-to-source calls; the object has
no undefined symbol. The loader reports two *selections*, independently of
the source body count, correcting its former ambiguous `functions=2` label.

The initial whole-module clone retained unrelated kernel file assembly;
the lifter stopped before codegen with an invalid-register diagnostic.
That failure is kept. LLVM extraction from the C++-selected module now keeps
its data initializers and selected bodies, omitting unrelated module assembly.
Source inline assembly and unresolved calls remain visible. An unresolved
object symbol stops the pilot rather than becoming a native dependency.

Execution uses separately identified `e5604910b` with NET/test-run support;
canonical admission uses its NET=n source image. Source IR, config and saved
raw BTF are canonical; the overwritten canonical ELF is not used. There is
no kernel change, native object takeover, caller helper or substitution.
This establishes private constructor/consumer behavior, not shared RTC
authority, hardware/clock access, arbitrary caller contexts, SMP, ownership
transfer or all-eBPF boot. Locking, allocation and owned references remain open.

ELF/entrypoint checks, the 100,000-call runtime reference model and **179
current M2 working-checkout host tests** pass. Removed Python producers
remain absent (0/82). U's distinct scoped bodies move **28→31
compiled/admitted/running (+3 each)**. M2 independently joined the prior
time pilot: **44→46/21,462** in `9e2df3d2`; these RTC bodies await its join.
They are configured symbols but absent from the historical BusyBox trace.
Complete-subsystem/switching admissions stay zero. Fourteen foreign dirty
transitional cleanup regions remain untouched under the shared git rule.

Raw: `results/u-rtc-write-closures-20261007.tar.gz`, **66 byte-verified files,
3,048,597 bytes**, SHA-256
`3c43e098e314536b3f4c2bb34d7d6e0035fcbf3c7ed8cf8fac1f66ac46cc3f05`.
Source/final bitcode, exact object, fixture declarations and binaries stay in
`.build/u-rtc-write-closures/`. Ten redundant own outputs (135,359,028 bytes)
were deleted after recording their hashes; expanded raw logs were deleted
after byte-for-byte archive verification.

Reproduce with the current C++ component linker (its exact build command is
recorded in `linker-build-command.json` inside the archive):

```sh
mkdir -p .build/u-rtc-write-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-rtc-write-closures/component-link \
  .build/u-rtc-write-closures/subprograms.so
python3 experiments/u-imports/run-write-closures.py --pilot rtc \
  --source-linker .build/u-rtc-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-rtc-write-closures \
  --results results/u-rtc-write-closures-20261007
```
