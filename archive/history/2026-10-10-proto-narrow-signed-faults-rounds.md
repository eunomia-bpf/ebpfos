# Narrow signed faults — retained report

Commands retain their original repository working-directory context.

## Original README

# Narrow and signed faulting loads

Question: do signed BPF v4 loads preserve sign extension and fault recovery
at a real kernel page boundary, compared with BPF v3 and native instructions?

Setup: one native module supplies a mapped `vmalloc` page and its confirmed
unmapped guard to two stock raw tracepoint components at a time. Clang 18
compiles unsigned and signed interpretations at 8/16/32/64 bits for BPF v3
and v4: sixteen small components. CO-RE relocates `sock_common.skc_state`,
`sock_common.skc_family`, `task_struct.tgid` and `timespec64.tv_sec`;
`bpf_rdonly_cast` describes each as an untrusted pointer. Subtracting the
relocated field offset before the cast places that field at the fixture's
numeric address. This intentionally studies load semantics; it supplies no
live-object or lifetime proof.

Each native width/sign variant tests thirteen addresses: words filled with
`0xa5`, zero and `0x25`, then offsets -8 through +1 relative to the guard.
Native MOV/MOVZX/MOVSX loads use stock `EX_TYPE_UACCESS`, an initialized
`0x1122334455667788` destination and a separate fault flag. Each corresponding
compiled component reads every address 32 times. No kernel, verifier or JIT
changes; no NULL/user-range inputs.

Result: real four-vCPU x86 KVM, 104 matching native controls, sixteen admitted
components, 6,656 compiled reads and zero deviations from their stated
contracts. Of those reads, 2,432 faulted and returned zero, including signed
v4 loads. Native faulting instructions retained the sentinel with flag 1.
Mapped loads preserved the complete unsigned or sign-extended result; for
example byte `0xa5` became `0xa5` unsigned and `0xffffffffffffffa5` signed.
A mapped zero remains indistinguishable from a recovered fault in the
compiled value alone. Partial crossing loads returned zero, not a prefix.

| Width | Unsigned instructions / JIT bytes, v3 and v4 | Signed v3 | Signed v4 |
|---|---|---|---|
| 8 | 35 / 207 | 37 / 215 | 35 / 207 |
| 16 | 35 / 207 | 37 / 215 | 35 / 207 |
| 32 | 35 / 208 | 37 / 216 | 35 / 209 |
| 64 | 35 / 196 | 35 / 196 | 35 / 196 |

These sizes include casts and reporting. v3 narrow signed code uses a load
and two shifts; v4 uses one signed load. Saved native text contains the
corresponding MOVSX instructions. Verifier logs retain the signed ranges
for v4 byte/halfword/word results. No cycle or performance claim is made.

What it teaches: signed load selection changes instruction count without
restoring a source fault flag or initialized destination. A value-plus-status
KOperation still needs its exact source exception contract. Toolchain detail:
the exported signed v4 field loads have opcodes `0x51/0x49/0x41`
(`BPF_PROBE_MEMSX`), versus object/verifier input `0x91/0x89/0x81`
(`BPF_MEMSX`). Unsigned exports show ordinary memory-load modes instead.
Interpret these representations separately. This bounded fixture does not
study concurrent reclamation, entry context, every address class or kernel boot.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3 / GNU ld 2.42. Components: Clang 18.1.3; controller: C++ with
libbpf's C API. Image/BTF inputs were read in place.

Raw: `results/px3-narrow-signed-faults-20261010-01/` contains compressed
build/disassembly, serial, verifier logs, own objects and admitted machine
bytes. [measurements.csv](../../experiments/proto/archive/native-abi/narrow-signed-faults/measurements.csv) extracts all admission, size,
native-value and compiled-count/value records; [load-modes.csv](../../experiments/proto/archive/native-abi/narrow-signed-faults/load-modes.csv)
extracts object/exported field opcodes and relocated offsets. This is the
only run created for this prototype; it passed without a diagnostic retry.

```sh
python3 experiments/proto/archive/native-abi/narrow-signed-faults/run.py --out results/px3-narrow-repeat
```
