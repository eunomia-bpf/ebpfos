# Aggregate pointer-word identity through a stack copy and a typed callee

Executable regression for the shape the real compiler request dies on at packed
instruction 103153:

```
103153: (79) r1 = *(u64 *)(r2 +8)     ; reload the aggregate's 2nd word
103154: (79) r1 = *(u64 *)(r1 +48)    ; deref its pointee
103156: (79) r1 = *(u64 *)(r1 +24)    ; R1 invalid mem access 'scalar'
```

A caller copies a 16-byte aggregate holding **two pointer words** from the arena
to its own frame, a typed callee reloads both words, and only the second is
still dereferenceable in the failing trace. The reloaded word is a bare scalar,
so the dereference is refused.

## Run

```sh
tests/aggregate-pointer-identity/run.sh <kernel-out> <new-result-dir>
```

The kernel needs `CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT` and `CONFIG_NET`
(upstream requires `NET` for `BPF_PROG_TEST_RUN`). `kernel-x86_64-arena-storage`
has all three. The eBPFOS KOperations are not needed.

## The three asserted cases

| case | memory | program | expected |
|---|---|---|---|
| `P_null` | first word `0`, second a real arena node | both words re-typed before dereference | VERIFIED, JIT'd, returns the second word's pointee (`0x41`) |
| `P_nonnull` | first word a real node | same verified program (same fd) | returns `0x82` — **both** identities dereferenced |
| `N_no_cast` | — | identical copy, second word dereferenced **without** re-typing | REJECTED, `invalid mem access 'scalar'` |

`P_null` and `P_nonnull` share one loaded program and differ only in memory, so
the data is the only variable; the callee branches on the first word so the
verifier explores both the null and non-null successors rather than pruning one.

`N_retag` (a helper result, not a copied word, routed through the cast) is
**recorded, not asserted**: the pinned verifier is permissive on
`addr_space_cast`, so the probe reports what upstream does rather than asserting
a toolchain contract upstream may not hold. On the recorded run it is accepted,
which is the honest measurement and is exactly why the *producer* must only emit
the cast for words whose arena authority came from the copy — a rule this probe
cannot enforce from the consumer side.

## Recorded result — real 4-vCPU KVM

`kernel-x86_64-arena-storage`, 4 vCPUs, `probe_exit=0`:

```
P_null jited=150 retval=65 expected=65
P_nonnull retval=130 expected=130
N_no_cast rejected: invalid mem access 'scalar'
N_retag accepted (pinned verifier is permissive on addr_space_cast)
AGGREGATE_POINTER_IDENTITY_EXECUTION_PASS
```

Raw: `results/aggregate-pointer-identity-kvm-20260919/`.

## The oracle is mutation-tested, not assumed

Three mutations of the probe, each run in real KVM, each of which must fail:

| mutation | change | result |
|---|---|---|
| B | second word's pointee `0x41` → `0x99` | `P_null retval=153` → FAIL. Proves `P_null` really dereferences the second word rather than returning a constant. |
| A | first word no longer dereferenced | `P_nonnull retval=97` → FAIL. Proves the first word's identity is asserted independently of the second's. |
| C | `N_no_cast` changed to re-type | `N_no_cast unexpectedly verified` → FAIL. Proves the negative control is sensitive to the property it claims to test. |

Raw: `results/agg-mutA-kvm-20260919/`, `results/agg-mutB-kvm-20260919/`,
`results/agg-mutC-kvm-20260919/`.

## Expected contract for the producer

1. **Both words of a 16-byte two-pointer aggregate are pointer words.** A copy
   to the caller frame preserves their authority; reloading either one must
   leave it dereferenceable, not a bare scalar. The failing trace loses exactly
   the second.
2. **The re-typing cast belongs to the reloaded word, derived from the copy.**
   The negative shows the cast is load-bearing: remove it and the verifier
   rejects the dereference, which is the current failure.
3. **The cast must not be applied to arbitrary scalars.** `N_retag` is accepted
   by the pinned verifier, so the consumer-side test cannot be the guard; the
   producer must not emit the cast for a value whose arena authority did not
   come from the copy. Per project rules the LLVM pass sidecar is the authority
   for object identity and provenance, and a scalar must never be retagged.
4. **Null and non-null first words are both legal.** The frontier's guard
   (`if (!nd) return`) means the verifier must accept a zero first word without
   treating it as evidence that the aggregate is unusable.

This is a measurement and contract regression, not production compiler output,
and it is not evidence of BusyBox continuity. It special-cases no struct,
function, subsystem or source path: the programs are hand-built and the
properties asserted are about pointer words in a stack copy.
