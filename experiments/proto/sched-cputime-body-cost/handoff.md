# U / V / P handoff

The demonstrated large scheduler-body cost is `cputime_adjust`'s lowered
128-by-64 division: baseline182–198 ns on zero-high products, native27–30 ns.
A checked fast path brings those cases to32–34 ns; the combined range/outlining
form reaches30.3 ns on the small/edge/monotonic cases. Wide inputs still cost
about184 ns versus native31–33 ns. Same-image KVM, separate oracle, real current
prev_cputime, direct bindings, unchanged verifier/JIT and limits. Timestamps
add a per-call floor; copy distributions and negative contrasts are retained.

For U, keep the original lifted arithmetic's full semantics:

```text
if high == 0 and divisor != 0:
    quotient = low / divisor          # ordinary BPF 64-bit division
else:
    quotient = existing_64_round_divider(high, low, divisor)
continue the original monotonicity/output/lock-release code
```

Do not replace the general high-half case with low/divisor. Do not convert
zero-divisor/overflow cases to a new error policy. The transformation preserves
the existing wide fallback and all native calls/source memory effects. The
recognizer checks exact recurrence, bit order, loop count, purity and live-out.

For U/P, add a small-operand path **before** constructing the limb product:

```text
if a <= UINT32_MAX and b <= UINT32_MAX and divisor != 0:
    quotient = (a * b) / divisor
else:
    quotient = wide_product_quotient(a, b, divisor)
```

`wide_product_quotient` contains the original wide multiply, the high-zero
fast divide and the complete restoring loop. It is a separately verified GLOBAL
function of three i64 parameters and an i64 result, no memory/native calls.
No external continuation or resume state is needed. The caller keeps the
original ordered loads, source stores and lock calls. The range recognizer
proves that the actual high expression is zero and the low expression equals
the 64-bit product under the guard. It refuses deliberately corrupted high
and low expressions. It does not infer multiplication from an SSA name.

For V, the inlined range-path control fails at1,000,001 processed instructions.
All three copies refuse. The outlined form admits at10,451, including the
independent scalar callee's proof. The outline-only control admits at10,475.
This is normal decomposition into compiler functions, with every function
checked and every budget unchanged; no custom verifier or instruction hiding.
Preserve the parent's source write rows type58365, offsets0/8, size8. The scalar
callee needs no new authority. Actual callers still prove valid prev_cputime
construction/lifetime and the ordinary scalar input/output extents.

For P, the parent has7 LLVM spill slots/56B before outlining and4/32B after;
the helper has none. Do not count its native callee-save pushes as spills.
Outlining alone does not give a reliable speed win. The combined form also
skips limb arithmetic, and one loaded copy reverses the small median saving;
no independent per-spill latency follows. A full-width fast divide remains
the large remaining target. Any hardware DIV lowering needs the original
nonzero-divisor/quotient-fit and fault obligations; no new operation is built
or approved by this experiment.

The full198-member census is in inventory.csv:13 spilling originals /196B,
178 NULL sites,67 native-call sites,18 loop functions. The twelve other spill
functions, fifty other native callers and sixteen other loop functions still
need timings with valid objects/callers. Earlier62 scalar and five task-reader
forms reproduce from the current source archive but retain their old timing
images/protocols. Current coverage is one new body plus67 historical bodies;
130 originals remain untimed. A complete-set cost ranking is still open.

Loader detail: use the image's matching libbpf and normal source-authority
preparation with COMPONENT|SLEEPABLE for this syscall load. With the generic old
archive, the callback prepared two rows but the verifier reported missing
authority. The image archive fixed that failure without changing rows or checks.
Full normal checks then accept the real task member; no private map or typed
byte container substitutes for it. The native carrier is measurement-only.
Raw receipts, all failed loads, JIT/helper bytes, tails and input/result CSVs
are linked from README.md and analysis.md.
