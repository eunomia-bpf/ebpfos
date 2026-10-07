# Replayed inlined source roots — 2026-10-07

**77/21,462 configured-image functions (0.3588%), in measured private caller
contexts.** The original `timespec64_add_safe` and `ns_to_timespec64` bodies
add two functions; their original `set_normalized_timespec64` callee repeats.
No complete subsystem, concurrent switch or two-view execution is established.

## Why these roots count

The design's verification unit includes functions inlined into its owner.
The previous evidence join required a measured root to retain a named FUNC
body. That excluded these two algorithms even though ordinary LLVM inlining
compiled them into the admitted driver. Scope names alone remain insufficient:
they cannot establish the original algorithm or exclude a probe-only fixture.

M2 freshly extracted the three bodies from the saved canonical linked IR and
reproduced U's recorded C++ compiler chain at `0e10a5b3`. Source bitcode, generated
raw-BTF declarations, six write records, source-ABI driver, final IR and final
BPF object all match the producer artifacts byte for byte. Frozen C++ sources,
headers, command arrays and comparisons are archived. `P_X86_TABLE` uses the
recorded opcode table. An initial replay omitted that required environment
variable and aborted; its log is retained. No product pass is changed.

The exact final object then passed a fresh four-vCPU KVM load on the canonical
stock image: **650 analyzed instructions**, unchanged 1,000,000 limit,
max/total/peak states **1/25/25**. Actual loaded FUNC bodies are the driver and
normalizer. The read-only C++ scope census attributes 16 non-debug instructions
to safe addition and 42 to nanosecond conversion in the verified driver. Source
and final call graphs are closed; the normalizer's two empty compiler barriers
remain in LLVM IR. Their presence grants no machine-operation exemption.

The report join now permits an inlined measured root only when its whole source
selection has been replayed and it has surviving instruction scopes in a
reachable verified owner. The default named-body requirement remains when
that replay is absent. Tests retain rejection of probe-only roots, incomplete
source replay, omitted callees and unverified/unreachable owners. Previous
inline-only diagnostics remain uncredited until separately replayed; this
step does not silently reclassify V's callback lists or older queue/tree tests.

## Differential review and retained failures

U's separate native and BPF four-vCPU guests supply **1,024 paired cases /
zero differences**, two input modes of 512 seeds. An independent integer review
checks all eighteen reported words: return/flag, eight storage words, scalar
inputs and final time fields. It covers carry versus saturation (overflow sets
nanoseconds to zero), S64_MIN/MAX and nonnegative remainders for negative
nanoseconds. Guards are reported scalar outputs, not independent volatile
memory snapshots. These are bounded private input contexts, not universal
functional equivalence or generally callable shared-field range contracts.

The earlier map-backed operands remain rejected at **1,000,001 instructions**
with the original normalization loop and unchanged limit, states 4/10,012/10,012.
The same stack caller without register-result inlining fails BPF code generation
with `aggregate returns are not supported` / `only small returns supported`.
The ledgers retain both outcomes separately: **20 fixture load controls**, and
**five compiler attempts** (four MC-lowering attempts and one aggregate-ABI
codegen control). Compiler failures are not verifier failures or extra paired
cases. No general write/loop idiom is marked handled.

Total successful selections: **40 / 69,696 paired cases / zero differences**.
The conditional idiom ranking remains closure-wide. Candidate-context admission,
shared synchronization, ownership, live migration and the compiled switching
runtime are still open.

## Identities and reproduction

Canonical source `2d3e88d9f`, LLVM18.1.3, saved raw BTF/config/IR/image under
`/workspaces/canonical/20261006-2d3e88d9f/`; the overwritten ELF is not recounted.
Canonical image SHA256:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Producer execution image: clean upstream `e5604910b`, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Stock verifier source SHA256:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Final object SHA256:
`7cbe477837be71cd61d23cb1084f1450b003bb301b1fc75cecd0f46631748a2c`.

Raw: `results/m2-inline-source-round-20261007.tar.gz`. Selected IR and exact
objects are retained there for the replay cited by this commit; no kernel image
or whole linked IR is copied into results. The archive retains original U logs,
map-backed rejection, byte comparisons, C++ graphs/scopes, numeric review,
canonical guest output and report inputs. [U's pilot](../u-imports/TIMESPEC-ARITHMETIC-CLOSURES.md)
retains its original controls and caller limits.

After unpacking the raw archive, the saved `replay-commands.json` lists the
actual C++/LLVM compilation commands; set `P_X86_TABLE` to its `opcodes.tsv` for
the x86 pass. To review the completed replay and guest data:

```sh
python3 experiments/m2-busybox-set/review-time-closure.py \
  --raw results/m2-inline-source-round-20261007
python3 experiments/m2-busybox-set/time_arithmetic_state_review.py \
  --native results/m2-inline-source-round-20261007/u-recorded/native-kvm.log \
  --bpf results/m2-inline-source-round-20261007/u-recorded/bpf-kvm.log \
  --out results/m2-inline-source-round-20261007/numeric-review.json
```
