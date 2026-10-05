# Scalar retry checkpoints (2026-10-05)

`p-loop-steps` lowers an unbounded scalar retry loop to steps of at most
64 iterations. L1 keeps up to 64 bytes of scalar state in the native call's
scope, re-enters the provider on the same CPU, and holds one binding invocation
and epoch lease until completion. There is no native fallback between steps.
Kernel substrate: `322fa3491`, pushed before the parent gitlink.

The real-argument entry generator now exposes `--loop-plugin`; see
[entry integration and paired results](ENTRY.md). It preserves direct
in-place arguments across resumes and rejects staged output storage.

The lowering handles one natural loop with a unique latch, no nested loops,
and a void or integer result. Integer header PHIs and integer fields read
from aggregate PHIs are saved. Pointer arguments and pure invariants are
recomputed, including values used by post-loop processing. Exit merges retain
the original values on paths that bypass the loop. Pointers and pre-loop
memory snapshots are not serialized. ScalarEvolution-derived bounds are left
for iterator lowering, which this pass does not implement.

The opt-in root must have one direct call in an acyclic raw-tracepoint entry
with no ordinary callers. Void bodies can also be lowered in isolation for
diagnostics; rerunning after linking adds the entry guard. Invoke after
section conventions and instruction lifting:

```sh
clang++ -fPIC -shared tools/componentizer/plan/loop_steps.cpp -o loop-steps.so \
  $(llvm-config --cxxflags --ldflags --libs core passes analysis)
P_LOOP_ROOT=set_dumpable opt -load-pass-plugin=./loop-steps.so \
  -passes=p-loop-steps,verify lowered.bc -o stepped.bc
```

The entry must bind the same in-place arguments on each step. A private
continuation flag skips its completion postlude and output publication on
yield. Entries that repeat copy-in or other source effects on resume are not
supported. The `ebpfos.resumable` function attribute tells linker consumers
that this body requires its L1 entry; ordinary compiled callers need
continuation propagation before they can call it directly.
Stock verification still rejects any resource scope left open at a yield.
See [multiple blocks and scalar returns](CFG.md) for the latest paired checks.

## Evidence and counts

`test_loop_steps.py` differentially compares original and transformed native
code on 1,000 inputs each for scalar and aggregate state. It covers chunk
boundaries, recomputed pointer offsets, scalar invariants shared with initial
PHI values, and a prelude that must run once. Bounded and pointer-state loops
remain unchanged. Both transformed fixtures emit canonical BPF.

The four-vCPU KVM pair uses the original canonical `set_dumpable` body from
`/workspaces/canonical/20261004-f696333e3/linked-ir.bc`, after the existing
section and MC instruction passes. The control fails stock verification with
`infinite loop detected`; the checkpointed body is admitted and executes,
leaving the private `mm.flags` word equal to 1 and all other words unchanged.
The separate 129-iteration fixture checks three provider entries per logical
call: **129 entries / 43 calls**, final counter **128**. The source fixture
completed **52 calls** and checked its full private memory result.
BusyBox prints the expected output, and
there are no additional native fallbacks after publication. Raw evidence:
`results/p-loop-steps-20261005/`, particularly `final-{control,source,steps}/`
and `compiler/`. LLVM/Clang 18.1.3; Linux 7.1.8; image hashes are in each run.
The image uses the canonical config with LTO disabled for this mechanism build.
It includes V's concurrent pointer-tag source additions; the paired control
and lifted object use the same image. P changed no verifier code or limits.

This unblocks **one root** in a paired source-body test on the new L1 image:
**1→1 compiled / 0→1 admitted / +0 native functions composed**. Its object
works on private map storage; it does not establish writable access to a live
native `mm_struct`, or replacement of native `set_dumpable` calls.

The six infinite-loop first failures in P's paired pinned cut are:

| Root | ID | This step |
| --- | ---: | --- |
| `set_dumpable` | 12984 | One live 64-bit observed value; admitted on new image |
| `down_read_trylock` | 5009 | Multiple blocks and a non-void result |
| `hrtimer_active` | 6341 | Nested retries and loaded pointer state |
| `ktime_expiry_to_cycles` | 6439 | Multiple blocks and a non-void result |
| `ktime_get_coarse_real_ts64_mg` | 6452 | Multiple blocks and nested retries |
| `set_root.14189` | 13085 | Nested retries and loaded pointer state |

Latest pinned selected cut cited from M2: **892 compiled / 221 admitted
programs** (115 source-bearing, 106 probe-only); latest separate route:
**27 substituted / 24 exercised**. This opt-in step is not applied to that
selection, and the pinned image lacks the step services: **no pinned-cohort
compiled, admitted, or composed gain is claimed**. P's last full paired census
remains 888/159 (`results/p-asm-xadd16-20261004/canonical-paired/`).
Next: apply the root lowering through the typed entry pipeline on a newly
matching image, then extend CFG/state handling to the other five loop roots.
