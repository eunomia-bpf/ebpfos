# Successor `-5` (BAD_CALL) frontier at HEAD 6b955be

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

and deliberately leaves it in place, recording
`resolution="upstream-linux-verifier-jit-kfunc-deferred"`,
`compiler_service_required=True` (runtime.py:226-236). The successor executor has
no branch for that deferred form, so it takes the generic pseudo-call path.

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

## Status
The lane is already addressing this class: commits
`61351b8 runtime: defer control-only BTF kfuncs`,
`2ad9fda generator: bind authenticated numeric iterator kfuncs`,
`8078547 compiler: lower authenticated countdowns to numeric iterators`,
`c60653c image: admit authenticated numeric iterator lifecycle`.
The next authoritative gate is the 4-vCPU workload KVM run after that batch is
implementation-complete.
