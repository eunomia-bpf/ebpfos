# Dominating source alignment across joins and loops

The LLVM pass now checks actual CFG dominance rather than following only unique
predecessors. Alignment comes from an executed aligned access on the same SSA
object (accounting for constant field displacement). This establishes alignment
only, not object identity, bounds, lifetime or write authority.

15 production-pass tests pass, including both executed diamond branches and
negative cases for one-arm, latch-only, unreachable and overflowing evidence.
Replaying v79 successor.resolved.ll with a helper compiled from parent f32beaa
lowers0 further operations; the repaired helper lowers153 across113 functions.
`actual-source-changes.json` records those per-function counts. This comparison
uses the retained resolved IR, not a claim about an unbuilt fresh full image.

The real four-vCPU KVM run loads the included source-generated operation.bin
through the pinned upstream verifier/JIT. Both branch selectors execute; each
returns1, writes its expected marker17/23 and leaves atomic words9/7. Other map
words remain unchanged. The verifier processes169 instructions and JIT emits550
bytes. Raw stdout, stderr, identities and QEMU command are retained here.

This is a source-operation diagnostic, not the BusyBox workload or canonical
make kvm-test gate. No pointer-authority repair is claimed.

```sh
python3 tests/atomic-source-lowering/test_atomic_source.py
python3 tests/atomic-source-lowering/generate.py /tmp/opencode/v82c-atomic-execution
BPF_OPERATION=/tmp/opencode/v82c-atomic-execution/operation.bin PROBE_SOURCE=/workspaces/repository/tests/atomic-source-lowering/guest.c EXPECTED_MARKER=LLVM_SOURCE_ATOMIC_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/llvm-source-atomic-dominance-20260908-v82
```

Use new output directories when reproducing. Earlier scratch compiler failures
remain under /tmp/opencode/v82-atomic-execution and v82b-atomic-execution.

The fresh full v82 source image and portal builds subsequently passed. Comparing
their resolved IR against v79 independently confirms153 added operations across
113 functions (full-source-changes.json). The full request passed with1,461
components,138,070 instructions and6,972 compiler calls. Its real four-CPU
upstream compiler run rejected slab_alloc_node cache+64 at23496 with scalar R6,
after402 processed instructions. That failed workload attempt is retained
separately in results/upstream-jit-busybox-compiler-20260908-v82/ and is not
promoted to positive execution evidence.
