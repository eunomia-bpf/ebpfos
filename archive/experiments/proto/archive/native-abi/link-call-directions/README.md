# Direct calls across a compiled/native boundary

Question: after resolving a binding once, does a switchable call cost more
than an already-fixed direct call, for native-to-compiled calls and for a
compiled function that calls native code?

The preceding [entry-cost study](../../performance/bound-entry-cost/README.md) attributed
RT's 37.5 us interval primarily to mismatched clocks and instrumentation.
Its native-to-BPF adapter still constructed an argument frame and cost about
2.7 ns extra. The earlier [native static-call study](../../performance/native-static-call-cost/README.md)
did not enter JIT code. This prototype tests typed scalar global BPF functions
directly, without that adapter, and measures a resolved native import.

## Setup

Separate native and compiled KVM guests use the same existing Linux
7.1.8-00269-gb809cfaaf37b-dirty #63 image, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
four vCPUs/1 GiB, controller pinned to CPU0, `kvm-clock`. GCC13.3.0 builds
the native test carrier; Clang18.1.3/BPF v3 builds the compiled functions.
This historical image differs from current WK and pristine upstream.

Each BPF object contains two **global**, independently checked functions:
`unsigned compiled_leaf(u64,u64)` performs a small scalar expression;
`compiled_import` calls the corresponding real native C test function and
XORs its result. A normal raw-tracepoint root calls both globals so their
contracts and complete dependencies are checked. The root is never invoked
as a scalar function. All input arguments to the selected globals are
scalars; there are no pointer or caller-specific range assumptions.

The publisher checks actual BTF global linkage, unsigned32 result and two
unsigned64 arguments, selects that admitted subprogram's existing JIT address,
and retains its parent program reference. These scalar arguments use the same
x86-64 argument registers in C and BPF. It updates two Linux inline static-call
sites to that exact target: an already-fixed direct control and the switchable
site. It then waits for Tasks RCU before releasing the old program reference.
The selected globals use only scalar arithmetic and the stated native import;
this experiment does not infer a general helper/effect contract from a
prototype alone. No compiled function is registered as a native kfunc.

Three separately loaded copies, 201 single-call trials and101 windows of4096
calls rotate fixed/switchable/native controls. Each window includes the loop
and amortized clock bracket. Single-call timings include clock/dispatch costs;
they do not resolve sub-nanosecond differences. All observations, negative
differences and outliers remain. Native calls have a compiler barrier so the
compiler cannot hoist them out of the loop. Module control locks and binding
operations are outside the timed ordinary calls.

## Result

All four objects admit under normal checking: each has17 BPF slots, three JIT
functions totaling137 bytes, and18 processed instructions under the unchanged
1,000,000 limit. The two relevant function bodies are44/35 JIT bytes.
All6,040 timing windows return the expected results. Three attempts to use
the context-pointer root as a scalar entry refuse. Sixteen later publications
select the expected generation/result in both call shapes. Module unloading
succeeds after deferred references drain.

| Hot median, ns/call | Fixed direct call to that JIT body | Switchable call to that JIT body | Native implementation control |
| --- | ---: | ---: | ---: |
| Native caller → scalar BPF leaf | 2.739 | 2.737 | 2.437 |
| Native caller → BPF function → native callee | 3.950–3.979 | 3.950–3.977 | 4.255–4.285 |

For the **same JIT target**, paired switchable-minus-fixed medians are
−0.0024 to−0.0049 ns/call. This is clock quantization/noise, not a measured
speedup. Their middle halves are generally near zero; one import copy spans
−0.010 to+0.151 ns. The data support no measurable hot median binding cost
beyond the fixed direct call in these fixtures. They do not establish exact
equality for every call or a latency bound. Paired p99 differences reach
7.3–8.5 ns/call; raw single-call p99s are40–60 ns, including the clock floor.

The leaf is about0.30 ns above its native implementation; the import shape
is about0.31 ns below its C control. Different JIT/native instructions,
entry sequences and layout remain. The negative contrast is not a general
claim that compiled native imports are faster. The direct-call binding itself
adds no counters, locks, lookups, argument-frame copying or activation guards.

Disassembly checks all four loaded `compiled_import` bodies. Each contains
exactly one **`E8 rel32` direct call**, resolving to the actual
`link_native_a` or `link_native_b` address in that guest. No dispatch lookup,
type lookup or indirect call occurs at that edge. The two functions have the
same checked native prototype; the native test bodies are identical between
the native and compiled guests. [Call targets](call-shape.csv) retain actual
addresses/opcodes and compressed disassembly remains with the raw evidence.

## Exact shape for RT

1. Compile each selected function with its real scalar prototype as a global
   verification unit. Verify it and its complete call dependencies normally.
   Carry its type and execution-context/effect requirements into publication.
2. Resolve the callee and its native physical ABI before publication. Bind
   a native caller's typed call site directly to the verified global JIT
   function, rather than passing through a program-entry/context adapter.
   The tested prototype is unsigned32(unsigned64,unsigned64); other ABIs
   require their own compiler ABI lowering and proof.
3. Resolve native imports while loading the new compiled caller. The stock
   loader/JIT emits the ordinary direct native call. When an import binding
   changes, publish a new verified caller version with that binding and patch
   its entry; keep the old caller and its old callees immutable while active.
4. Retain the complete old code graph until external quiescence. These fixtures
   run only in non-sleeping task context, so the publisher uses
   `synchronize_rcu_tasks()` after removing old entry paths, then drops the
   old parent-program reference. No reader registration occurs per call.

The [held-call predecessor](../../performance/bound-entry-cost/README.md) separately tests
that its task grace period waits for existing non-sleeping calls, including
four explicit holds and sixteen concurrent switches. This new cost probe
does not repeat that measured concurrency question. Both inline sites in the
carrier are updated for the same selected version; their patch duration is
reported separately from the task grace period in [switches.csv](switches.csv).
The fixed control is itself a call instruction patched once to the same
dynamic JIT address; the native implementation control is a normal C call.

Apply this as a generic typed binding in RT, then remeasure actual function
entry coverage. The tests use small compiler fixtures, not additional Linux
replacements, and therefore add no WK running-in-place count. Source effects,
pointer/aggregate ABIs, per-task views, helpers needing invocation context,
sleeping calls, interrupts/NMIs and state migration remain outside this result.
The native carrier is test machinery, not the product runtime. No verifier,
JIT or budget change, custom code generator/cache, new KOperation or whole-image
batch is introduced. Linux owns text patching and deferred program destruction.

[Analysis](analysis.md), [medians and tails](latency.csv), [paired contrasts](differences.csv),
[admission](admission.csv), [function sizes/addresses](functions.csv),
[call targets](call-shape.csv), [functional/publication checks](checks.csv),
[switch times](switches.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-link-call-directions-20261015-01/`.

```sh
python3 archive/experiments/proto/archive/native-abi/link-call-directions/run.py --out results/NEW --stage build
python3 archive/experiments/proto/archive/native-abi/link-call-directions/run.py --out results/NEW --stage native
python3 archive/experiments/proto/archive/native-abi/link-call-directions/run.py --out results/NEW --stage compiled
python3 archive/experiments/proto/archive/native-abi/link-call-directions/report.py --raw results/NEW
```
