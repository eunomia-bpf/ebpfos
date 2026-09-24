# Successor `-5` (BAD_CALL) frontier at HEAD 6b955be

## Resolution (issue 5fcb1ae, superseded by b04696b)
`deferred_upstream_kfunc_relocation()` was given an in-place materialization of
the numeric-iterator sites: `MOV64_IMM r0, 1` replacing the canonical
placeholder, with `resolution="successor-bpf-numeric-iterator-control"` and
`compiler_service_required=False`. All 426 sites resolved; the runtime reported
`upstream_compiler_relocations=0`, `all_relocations_applied=true`, and the
previously failing `bpf_pc=0xffffffff903a3958` held `b7 00 off=0 imm=1`.

That placeholder was **reverted** by `b04696b` ("Keep numeric iterator calls
deferred until real execution"): the numeric-iterator calls must bind real
executed upstream-JIT code rather than a synthetic constant, so
`deferred_upstream_kfunc_relocation()` returns the deferred record for all
`bpf_iter_num_*` values again. The real-JIT binding now lives in
`tools/component-gen/upstream_jit_segment.py` plus the upstream compiler
artifact export. The analysis below still records why a non-NULL `r0` is the
only observable result the pass consumes, which is what an executed binding
must reproduce.

## Observable
Gate `results/selfhost-successor-head-6b955be-kvm/`: `launch_state=2` (the launch
invocation completed), `launch_result=0xfffffffffffffffb` = **-5 (BAD_CALL)**,
`bpf_pc=0xffffffff903a3958`, `portal=331`, `cr2=0x7f63d718d000`, zero portal
error traces. Earlier blockers are gone: no `-34`/ERANGE, no `cli;hlt;jmp` halt.

## Mechanism
The instruction at `bpf_pc` is, from the packed runtime image:

```
0xffffffff903a3958  0x85 reg=16(dst=0,src=1) off=0 imm=-1
```

`0x85` with `src=1` is a `BPF_PSEUDO_CALL`; the executor computes
`target = *pc + 8 + (s64)imm * 8 = pc + 8 - 8 = pc` -> a **self-call**.
`enter()` then returns `BAD_CALL` (depth/stack guard or the direct rejection of
an already-executable target).

The site is an **unapplied relocation**. `load-relocations.ndjson` records it as
`R_BPF_64_32`, `symbol="bpf_iter_num_new"`,
`provenance="llvm-btf-kfunc-provenance"`,
`application="compiler-service-required"`. `deferred_upstream_kfunc_relocation()`
(runtime.py:176) authenticates exactly this shape, including the canonical
placeholder

```
instruction == (BPF_CALL, BPF_PSEUDO_CALL << 4, 0, -1)
```

and left it in place, recording
`resolution="upstream-linux-verifier-jit-kfunc-deferred"`,
`compiler_service_required=True` (runtime.py:226-236). The successor executor had
no branch for that deferred form, so it took the generic pseudo-call path.

Scale: `applied-relocations.ndjson` in the gated runtime holds **426** such
deferred sites, over exactly **3** distinct kfuncs:

```
190  bpf_iter_num_destroy
118  bpf_iter_num_next
118  bpf_iter_num_new
```

## Upstream semantics to materialize (kernel/kernel/bpf/bpf_iter.c:784-835)
* `bpf_iter_num_new(it, start, end)`
  - `start > end` -> `s->cur = s->end = 0`, return `-EINVAL`
  - `(s64)end - (s64)start > BPF_MAX_LOOPS` -> zero, return `-E2BIG`
  - else `s->cur = start - 1; s->end = end;` return 0
* `bpf_iter_num_next(it)` -> `NULL` and `s->cur = s->end = 0` when
  `(s64)(s->cur + 1) >= s->end`; otherwise `++s->cur` and return `&s->cur`
  (a pointer into the iterator, i.e. an address, not a value)
* `bpf_iter_num_destroy(it)` -> `s->cur = s->end = 0`

`struct bpf_iter_num_kern { s64 cur, end; }` (16 bytes) is the state layout.

## Why the executor cannot resolve it
`target_successor_executor.py` has no branch for `BPF_PSEUDO_CALL` with
`imm == -1`; `call_instruction` maps every `src == 1` call to
`target = pc + 8 + imm*8` and hands it to `enter()`. There is likewise no
numeric-iterator portal: `bpf_iter_num_new/next/destroy` appear in neither
`portal-table.ndjson` nor `koperation-load-symbols.ndjson` nor
`component-graph/providers.ndjson`. So the deferred placeholder has no runtime
provider at all.

The gated runtime declares exactly that:
`runtime-image.manifest.json.inputs.upstream_jit_binding = None`,
`upstream_jit_native = None`, `upstream_compiler_relocations_deferred = True`.
That gate was produced with an empty `SELFHOST_SUCCESSOR_ROLE_UNIT_DIR`, i.e.
without the independently verified entrypoint program set that carries the
upstream compiler's resolution of these kfuncs.

## Fix shape
`bpf_iter_num_*` is control/state-only. A path-exact `r0` liveness analysis over
all 426 sites (per-section CFG, tracking whether `r0` still holds the kfunc
result along every path) shows:

* `bpf_iter_num_next` (118/118): the only reachable consumer of `r0` is
  `jcc r0, 0` (`0x55`/`0x15`, `imm=0`) - the pass's
  `icmp ne next, null` -> `has_next`, ANDed into the source countdown. A
  nonzero `r0` makes `combined == original_condition`, so every loop trip count
  is bit-exact.
* `bpf_iter_num_new` (112) and `bpf_iter_num_destroy` (172): `r0` has no
  reachable use at all; the remaining 24 sites propagate only to `EXIT`, and the
  LLVM pass discards the `i32` status and `void` result at SSA level.

So the correct per-site lowering is a non-NULL result in `r0` for `next` and an
unobserved value for `new`/`destroy` - uniform `MOV64_IMM r0, 1`, requiring no
target address, stack extent, iterator state, or portal.

Existing machinery built on: `NUMERIC_ITERATOR_KFUNC_SYMBOLS` /
`validate_numeric_iterator_kfuncs()` (target_successor_image.py:967-1012),
`NUMERIC_ITERATOR_LOWERING_REQUIRED` (921-964), and
`deferred_upstream_kfunc_relocation()` (target_successor_runtime.py:176-259).
Earlier commits landed by the lane: `61351b8`, `2ad9fda`, `8078547`, `c60653c`.

## Status
The numeric-iterator placeholder (`5fcb1ae`) is superseded by `b04696b`, which
binds the calls to real upstream-JIT code. The next authoritative gate remains
the 4-vCPU workload KVM run.
