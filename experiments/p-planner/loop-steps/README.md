# Scalar retry checkpoints (2026-10-05)

`p-loop-steps` lowers an unbounded scalar retry loop to steps of at most
64 iterations. L1 keeps up to 64 bytes of scalar state in the native call's
scope, re-enters the provider on the same CPU, and holds one binding invocation
and epoch lease until completion. There is no native fallback between steps.
Kernel substrate: `322fa3491`, pushed before the parent gitlink.
The subsequent [direct-slot integration](DIRECT-SLOT.md), kernel `e31e4a38a`,
shares this scope with L1's public direct entry and preserves nested scopes.

Loop splitting and completion guarding are entirely in `loop_steps.cpp`.
Run the pass after the compiler has linked the real entry to its root, before
inlining and BPF code generation. Python only orchestrates test commands.
The deleted Python entry generator is not needed. The old integration is
recorded in [ENTRY.md](ENTRY.md); it is historical, not a current CLI.

The lowering handles one natural loop with a unique latch, no nested loops,
and a void or integer result. Integer header PHIs and integer fields read
from aggregate PHIs are saved. Pointer arguments and pure invariants are
recomputed, including values used by post-loop processing. Loops whose state
lives entirely in memory use a one-byte continuation marker, with no saved
source values. Exit merges retain
the original values on paths that bypass the loop. Pointers and pre-loop
memory snapshots are not serialized. The companion `p-loop-iterators` pass
handles constant ScalarEvolution bounds with the stock numeric iterator;
see [its paired KVM result and limitations](ITERATORS.md).

The opt-in root must have one direct call in an acyclic entry with no ordinary
callers: either the diagnostic raw-tracepoint wrapper, or the C++ producer's
typed entry with `ebpfos.route.entry` metadata. `EBPFOS_ROUTE_SYMBOL` selects
the root in the unified driver; `P_LOOP_ROOT` overrides it for diagnostics.
Void bodies can also be lowered in isolation; rerunning after linking adds
the entry guard. Invoke after section conventions and instruction lifting:

```sh
clang++ -fPIC -shared tools/componentizer/plan/loop_steps.cpp -o loop-steps.so \
  $(llvm-config --cxxflags --ldflags --libs core passes analysis)
P_LOOP_ROOT=set_dumpable opt -load-pass-plugin=./loop-steps.so \
  -passes=p-loop-iterators,p-loop-steps,verify lowered.bc -o stepped.bc
```

The entry must bind the same in-place arguments on each step. A private
continuation flag skips its completion postlude and output publication on
yield. Entries that repeat copy-in or other source effects on resume are not
supported. The `ebpfos.resumable` function attribute marks both the private
stepped body and its exported entry. L1 must keep the same arguments and lease
across re-entry, and consume only the final return. Ordinary compiled callers
need continuation propagation before they can call it directly. ABI-owned
`byval`, `inalloca` and `preallocated` arguments remain unsupported: those
copies or allocations would be recreated on re-entry. See [typed-entry
integration](TYPED.md).
Stock verification still rejects any resource scope left open at a yield.
See [multiple blocks and scalar returns](CFG.md) for the latest paired checks.

## Evidence and counts

`test_loop_steps.py` compares original and transformed native code on 5,000
inputs across scalar, aggregate, memory-only, late-linked entry, and scalar
return cases. Fixed C test entries are compiled by Clang; they are not
production entry generators. It covers chunk boundaries, recomputed pointer
offsets, early exits, final-only publication, and a prelude that must run once.
Bounded and pointer-state loops remain unchanged. Objects are emitted directly
by LLVM, without assembly or ELF rewriting.

The latest memory-only KVM pair moves the diagnostic fixture from infinite
loop rejection to stock admission and execution: **132 entries / 44 logical
calls**, three steps per call. This is private per-CPU memory, not a new
native function replacement. See [the C++ pass result](CPP.md). The unified
cohort has no completed round yet; no compiled, admitted or running gain is
claimed for it. The counts below belong to earlier diagnostic pipelines.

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
Next: apply the pass after C++ real-entry emission in R's unified pipeline,
rank its first failures, then extend nested-loop state and iterator bound forms.
