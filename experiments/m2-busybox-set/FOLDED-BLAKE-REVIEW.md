# Folded assembly tables: admission and qualification — 2026-10-07

**Closure-complete headline unchanged: 84/21,462 (0.3914%).** The AVX512
stack failure is now a historical compiler control. The folded object loads,
but the separately run original native assembly traps on this CPU. This
does not qualify the root or the three dependent C wrappers. The repeated
SSE result supplies no additional functions or headline cases.

| Original body | Fresh canonical stock load | Saved execution evidence | New qualified roots |
| --- | --- | --- | ---: |
| `blake2s_compress_avx512` | 14,363 instructions; states4/25/25 | 1,024 BPF arithmetic cases; original native status132, `Illegal instruction` | 0 |
| `blake2s_compress_ssse3` | 14,220 instructions; states3/25/25 | 1,024 separate native/BPF pairs, zero differences; repeated selection | 0 |

Both fresh loads use four vCPUs and the saved canonical `2d3e88d9f` image,
LLVM18.1.3, and the unchanged stock 1,000,000-instruction/512-byte-stack
limits. Actual loaded FUNC records retain the source assembly body and
`write_closure_driver`. The BPF objects are:

- AVX: `d552ee27ef65e17c1e467bf9cec7676623312d232ea9a494a7a0e467c3d0b914`.
- SSE: `a993498a3d2aa94037e91b7e7c44e3e3065e7015b75e30036094725cd7d3470e`.

The recorded producer is `d19f47bb`. M2 rebuilt its C++ constant-loop,
constant-pointer-offset and subprogram passes, including committed headers.
Starting from each recorded lifted IR, the complete optimization/pass/codegen
sequence reproduces final IR and the loaded object byte-for-byte. This review
does not replay the initial MC source lift or prove instruction equivalence.
Two initially incomplete header snapshots failed to build the subprogram
plugin; those diagnostics are retained alongside the successful replay.

The saved guest's compressed execution payload is checked against its separate
execution file. Independent bounded integer Blake2s arithmetic checks every
one of the 50 reported words in each of 1,024 BPF cases for each body: the
128-byte state, unchanged 256-byte source, return and untouched indicators.
The cases cover one to four blocks, increments0/1/64/UINT32_MAX, counter carry
and finalization fields. The SSE native payload matches the BPF payload.
The AVX original native payload contains only `Illegal instruction`, with
four CPUs and status132. Lifted-native execution is retained as a diagnostic;
it cannot replace the original native oracle. Execution uses the separately
identified historical `b809cfaaf37b-dirty #63` test bed; fresh admission uses
the canonical image. No historical execution-image hash is invented.

The original caller's CPU-feature predicate and FPU/preemption entry contract
remain open. These private buffer tests establish no general caller admission,
shared-state ownership, complete subsystem, runtime switch or kernel view.
No verifier change, CPU-feature override, native fallback or instruction
interpreter is used. The earlier stack control stays in
[compiler attempts](closure-compilation-attempts.json); the successful but
unqualified AVX retry is in [diagnostics](closure-diagnostics.json).

The source graph and qualified outcome set have no change in this review.
The shared report retains 490 roots without bodies,13,709 reaching unavailable
bodies,1,324 reaching unresolved indirect calls,5,855 closed/unverified and84
qualified. Conditional coverage remains518 additional closure idiom sets for
field writes and1,178 after adding globals, unknown static loop bounds and
per-CPU. Complete subsystem/switch/two-view KVM tests remain0.

Raw: `results/m2-folded-avx-review-20261007.tar.gz` retains both exact objects,
selected lifted/final IR, frozen C++ producers, command logs, saved execution
and native trap, fresh canonical loads, and `review.json`. Whole linked IR and
images are not duplicated. Reproduce the report after extracting it:

```sh
python3 experiments/m2-busybox-set/review-folded-blake.py \
  --raw results/m2-folded-avx-review-20261007
```
