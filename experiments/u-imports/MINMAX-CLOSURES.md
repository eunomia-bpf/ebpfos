# Coalesced field-write closure — 2026-10-07

The previous C++ write analysis rejects the original min/max source at
`write is not an exact scalar BTF field`: LLVM coalesces structure assignments
into integer stores spanning two adjacent `u32` fields. The generic rule now
enumerates every complete integer/enum BTF leaf covered by such a store or
fixed record copy. It changes the source-write description, preserving the
instruction, address, alignment, volatility, ordering and branches. Padding,
partial leaves, pointers, unions, bitfields and multi-field atomics are refused.
Zero-length layout markers cover no bytes; the scalar regression exposed the
need to skip them. No permission, pointer trust or ownership is generated.

| Original source closure | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `minmax_running_max` → `minmax_subwin_update` | 2 | 2 | 2 |
| `minmax_running_min` → `minmax_subwin_update` | 2 | 2 | 2 |
| Distinct source bodies, shared callee counted once | 3 | 3 | 3 |

The compiled driver calls both roots, each invoking the intact shared callee.
All three are configured-image functions; none is in the 1,012-function
BusyBox trace. The linked program has four definitions and four direct call
sites, no external source implementation or unresolved indirect call. Private
storage has the source's 24-byte `struct minmax` layout and surrounding guards.
The write report has 38 scalar field records covering six distinct sample
leaves and four local-memory records; these are not 38 distinct fields.

Separate real four-vCPU KVM guests run the compiled BPF closure and the
original source compiled natively. **1,024 cases, eight updates each, zero
differences** in every return and six-word state after every update, plus
guards. The 512 inputs per root include zero/quarter/half/expired windows,
repeated and rising/falling measurements, and unsigned time/value wraparound.
This bounded comparison does not prove arbitrary shared or concurrent callers.

The exact final object passes a fresh stock load in the canonical image too:
**3,868 processed instructions**, unchanged 1,000,000 limit; four JIT
subprograms, 1,023 JIT bytes. Canonical syscall test-run is unavailable;
execution uses the explicitly different post-removal kernel `e5604910b`
with `CONFIG_NET=y`. Source IR, raw BTF, configuration and admission image are
canonical Linux `2d3e88d9f` / LLVM18.1.3. The saved raw BTF still matches the
published pin; the replaced `vmlinux` ELF is not used for this fresh pilot.

All **41 host contract cases pass**, including unchanged instructions,
coalesced/nested copies and the refusal boundaries. The original
`bprm_stack_limits`/`vm_stat_account` control is rerun: **2 compiled / 2
admitted / 2 running**, 1,024 paired cases and zero differences.

U's distinct complete source pilots move **7→10 compiled, admitted and
running (+3 each)**. The independently published M2 headline remains
**16/21,462** pending its evidence join; no whole-subsystem admission or
all-eBPF boot is claimed. General field authority, locks, allocation and
ownership transfer remain unproven. No native binding, caller helper,
substitution, arena adapter or kernel/verifier change is introduced.

Raw: `results/u-minmax-closures-20261007.tar.gz`: `final/` (commands,
identities, write report, both execution serial logs and canonical load),
`field-control/`, `current-host-contracts.log`, `baseline-contract.log` and
the recorded initial failures. Exact object and IR stay in
`.build/u-minmax-closures/`; the scalar control reuses
`.build/u-field-closures/`. Images remain in their existing kernel builds.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot minmax \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-minmax-closures \
  --results results/u-minmax-closures-20261007/repeat
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-minmax-closures/write-contract
```
