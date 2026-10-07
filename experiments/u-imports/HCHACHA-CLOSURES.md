# Integer-buffer write closure — 2026-10-07

The retained code audit found no further native-route implementation in
`tools/`, `runtime/` or `kernel/kernel/ebpfos/`. Prior removal/build/regression
evidence is in the [removal record](../../docs/history/2026-10-06-transitional-removal.md).
No native caller argument helper is introduced.

The generic C++ source-write analysis now records byte footprints for buffers
of any BTF integer element type, rather than requiring one-byte elements.
This supplies no pointer trust, enclosing allocation or write permission.
Stores/copies and their widths, addresses, alignment and ordering remain
unchanged; stock caller-context verification proves the actual accesses.
Void, pointer-element and record buffers receive no integer-buffer rule.

The previous tool stops on the original `hchacha_block_generic` at
`write is not an exact scalar BTF field` (`baseline.log`). After the rule,
the complete original closure compiles, links, passes the stock verifier and
runs, without unresolved external or indirect source calls.

| Source closure | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `chacha_permute` | 1 | 1 | 1 |
| `hchacha_block_generic` → `chacha_permute` | 2 | 2 | 2 |
| Distinct source bodies in this pilot | 2 | 2 | 2 |

One compiled fixture calls both source functions as private subprograms. The
write report records 16 state-word stores, two 16-byte output copies at offsets
0 and 16, and the 64-byte local copy and scrub. The original memory-clobber
barrier remains. The fixture supplies aligned private state and integer/byte
output storage, with surrounding guards; no live native object is used.

Separate real four-vCPU KVM guests run the BPF closure and original source
compiled natively: **1,024 paired cases, zero differences**. Compare all
16 state words, all 64 output bytes (including the unchanged tail beyond
HChaCha's 32-byte output), and guards. Inputs cover rounds 8/12/20, zero/varied
words and high/wrapping counter values. Stock admission processes 13,118
instructions under the unchanged 1,000,000 limit; actual JIT output has three
subprograms and 2,299 bytes.

The exact object is freshly loaded in canonical `2d3e88d9f` four-vCPU KVM.
`verified-bodies.json` reports the fixture, `chacha_permute` and
`hchacha_block_generic` together in one admitted program. Canonical test-run
is unavailable, so execution evidence uses the explicitly separate
post-removal `e5604910b` test bed. Source IR/BTF is canonical Linux 7.1.8,
LLVM 18.1.3. Exact image/compiler/source/object identities are recorded.

All 31 host contract cases pass, including integer-element writes, gaps,
fixed memory extents, negative/unknown extents, void-buffer refusal and the
existing atomic/record checks. The earlier ChaCha buffer pair is rerun with
the changed shared fixture: **2 compiled / 2 admitted / 2 running**, all
1,024 cases identical.

U's distinct source pilots move **6→7 compiled, admitted and running (+1
each)**; `chacha_permute` was already counted. The latest published M2
headline remains **13/21,462** before its independent evidence join.
General ownership, shared-field authority, concurrent synchronization,
switching and all-eBPF boot remain unproven.

Raw: `results/u-hchacha-closures-20261007.tar.gz`: `final/` (closure audit,
identities, both serial logs and verifier output), `canonical-admission/`
(fresh canonical load and exact object), `buffers-regression/`,
`host-contracts.log`, `baseline.log` and `artifact.tar.gz`. Large IR and
images stay in `.build/`; the small exact object is retained for replay.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot hchacha \
  --build .build/u-hchacha-closures \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --results results/u-hchacha-closures-20261007/repeat
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-hchacha-closures/write-contract
```
