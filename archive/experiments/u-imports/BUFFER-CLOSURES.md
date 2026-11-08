# Scalar-array and buffer write closures — 2026-10-07

Two additional BusyBox-traced source functions are compiled, stock-admitted
and executed: `chacha_permute` and `chacha_block_generic`. The latter's entire
source callee closure includes the former, and both run together in one BPF
program. No independently accepted leaves are joined to infer this admission.

| Source closure | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `chacha_permute` | 1 | 1 | 1 |
| `chacha_block_generic` → `chacha_permute` | 2 | 2 | 2 |
| Distinct source functions | 2 | 2 | 2 |

The generic C++ write analysis now understands BTF array elements, finite
affine byte-buffer footprints, and fixed-allocation memcpy/memset writes.
It records 17 source scalar stores, the output's 16 four-byte writes at
stride four, and two 64-byte private copy/scrub operations. Empty assembly
retains the source compiler barrier. No source computations or callees are
replaced, no output BPF is rewritten, and no native imports are introduced.
The report grants no stock-verifier authority; caller-context checking still
proves the real pointers, extents, accesses and loops.

Separate four-vCPU KVM guests execute BPF and the same original source IR
compiled natively. **1,024 paired cases, zero differences** in all 16 state
words, all 64 output bytes and surrounding guards. Inputs cover 8/12/20 rounds,
zero state words, varied words and unsigned counter wrap. The admitted
program has three JIT subprograms, 2,324 JIT bytes. The stock verifier processes
13,446 instructions under its unchanged 1,000,000 limit.

Sixteen host contract cases pass, including gapped strides (no continuous
blanket write range), unknown loop bounds, negative offsets, variable memory
extents, pointer/atomic stores, external implementations and local overflow.
The earlier scalar-field pilot is rerun: **2 compiled / 2 admitted / 2 running,
1,024 cases, zero differences**. U now has four distinct demonstrated write
pilot functions, up from two. These are scoped closure proofs, not a rollout.

Source: canonical Linux `2d3e88d9f`, LLVM 18.1.3. Test bed: post-removal kernel
`29b9b93fd` with NET/test_run support, reused from the preceding write pilot.
Private source layouts come from canonical BTF; no test-bed/native object is
imported. General shared-object authority, ownership transfer, concurrent
synchronization, replacement and all-eBPF boot remain unproven.

Raw: `results/u-buffer-closures-20261007/final/` (complete buffer run),
`fields-regression/` (prior scalar closures), `host-contracts.log`. Commands,
source/compiler/image identities, exact verifier log, both serial logs and
summaries are retained. Large IR and objects remain in `.build/`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot buffers \
  --build .build/u-buffer-closures \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --results results/u-buffer-closures-20261007/repeat
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-buffer-closures/write-contract
```

Latest published M2 result before this step: **6/21,462** (`3be4aaeb`). These
two additional closures supply scoped evidence for its next canonical join;
no larger subsystem or unsupported calling context is credited.
