# Private time outputs — 2026-10-07

Two original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass
the stock verifier and run together in a private compiled caller context.
Both have singleton source closures; neither depends on an external source
implementation. The C++ source/final graph reports, undefined-symbol report
and actual loaded BTF membership are retained with the result.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `set_normalized_timespec64` | 1 | 1 | 1 |
| `time64_to_tm` | 1 | 1 | 1 |

The existing C++ write-contract analysis records ten complete output fields:
two eight-byte `timespec64` fields and eight `tm` fields (seven four-byte
integers and one eight-byte year). It also records three local stack writes.
Original stores, normalization loops and function signatures remain. The
existing C++ signed-division lowering reports `changed=3 unmapped=2`; the
two remaining statements are the original empty tied-memory assembly in
normalization, accepted by LLVM's BPF backend without an x86 instruction or
native call. No new per-function rule or kernel service is introduced.

The fixture owns unpublished 16-byte and 40-byte objects with their exact
source BTF layouts and surrounding guards. For 512 seeds it invokes each
source export, retaining all bytes of its output, including calendar padding,
and the unused answer tail. Seconds range from -2,208,988,800 to
37,869,163,200. Nanoseconds include negative, subsecond and overflowing
values; four signed offsets span day boundaries. Actual bounded integer
construction is visible to stock caller-context verification. The unselected
object and both guards must remain unchanged. The native arm independently
checks nanosecond normalization by division/remainder and calendar field
ranges, then compares its original-source output with eBPF.

Separate **four-vCPU native and eBPF KVM guests match all 1,024 paired
cases, zero differences**. The exact object also passes fresh stock admission
in the canonical four-vCPU image: **1,809 analyzed instructions**, unchanged
**1,000,000 limit**; max states 14 / total 96 / peak 62. Actual admitted BTF
retains both source bodies and the driver: **three JIT subprograms, 2,024 JIT
bytes**. There is no unresolved object symbol. Source and final C++ graph
reports retain the two source definitions and both driver-to-source calls.

Execution uses separately identified `e5604910b` with NET/test-run support;
canonical admission uses the original NET=n image. Source/config/saved raw
BTF are the canonical inputs; the overwritten canonical ELF is not used.
No kernel change, native function substitution or argument helper is used.
This is private output behavior, not shared clock state, general write
authority, arbitrary-input termination, SMP ordering or all-eBPF boot.

The first fixture assertion included three stack records in its output-field
set and failed before codegen; its failure and records remain in raw output.
The corrected assertion distinguishes local allocation writes from output
fields. ELF/entrypoint host checks, the 100,000-call runtime reference model
and **175 current M2 working-checkout host tests** pass. Removed Python
product generators remain absent (0/82).

U's distinct scoped bodies move **26→28 compiled/admitted/running (+2 each)**.
The independently committed M2 headline is **44/21,462** pending its
join. `set_normalized_timespec64` has 556 historical trace events;
`time64_to_tm` is configured but absent from that trace. Those facts do not
prove their live BusyBox caller contexts. Complete-subsystem and switching
admissions remain zero; all-eBPF boot is untested. Fourteen foreign dirty
transitional cleanup regions remain untouched under the shared git rule.

Raw: `results/u-time-write-closures-20261007.tar.gz`. Source/final bitcode,
exact object, fixture declarations and binaries remain in
`.build/u-time-write-closures/`; redundant intermediate outputs are deleted.
The orchestration now also runs the existing read-only C++ body-graph tool
for source and final IR and records undefined symbols without modifying them.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot timewrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-time-write-closures \
  --results results/u-time-write-closures-20261007
```
