# U, V, P and RT: exact compiler shape

Measured result and limits are in [README](README.md), [analysis](analysis.md)
and [paired savings](paired-savings.csv). This is a generic C++ arithmetic
recognizer, with one matched site in RT's retained 135-member object, not a
function-name case in the compiler. The function names occur only in the
measurement selection.

## P/U: lower the product with shorter live ranges

`shape.cpp` recovers the complete lowered signed 64-bit-by-signed 64-bit product and
its 128-bit comparison with a sign-extended 64-bit average. It matches every
partial product, carry, constant and actual high-word correction. Matching
the low multiply alone is insufficient. The controls refuse a changed high
correction, missing low expression and unsupported unsigned comparison.

For unsigned 64-bit low words `a`, `b`, write each as two 32-bit limbs:

```text
t = a_hi * b_lo + ((a_lo * b_lo) >> 32)
w = (t & UINT32_MAX) + a_lo * b_hi
high = a_hi * b_hi + (t >> 32) + (w >> 32)
```

Both `t` and `w` fit unsigned 64-bit. Splitting the original product by powers of
2^32 establishes the high-word identity. Keep the actual original high-word
cross terms and freezes, and the existing low full 64-bit multiply and signed 128-bit
comparison. Integer operations wrap exactly as before. No load, store,
ordering operation, pointer contract or source branch changes. The normal
InstCombine/ADCE cleanup removes the dead old partial products.

This removes both spill slots, reduces JIT 707→650 B and saves 0.63–1.88 ns in
the paired sampled cases. The benefit includes altered arithmetic/register
allocation; it is not a separate measurement of two spills' price. Prefer
this form over outlining: the outlined helper still spills 16 B and its call
costs more. In the product pipeline, this could be emitted directly when
lowering the original wide multiply, before the partial-product graph grows.

## P/U: optional short multiply, exact fallback

Before the pure product suffix, test both signed 64-bit operands:

```text
if (a == sign_extend_64(truncate_32(a)) &&
    b == sign_extend_64(truncate_32(b)))
    result = (average >= (int64_t)(a * b));
else
    result = original_full_width_comparison;
```

A signed 32-bit×signed 32-bit product fits signed 64-bit, including INT32_MIN squared.
Only the equivalent arithmetic algorithm changes; this is not an iteration
limit, error path or a narrowed source interface. The full-width path remains
for every other input. The transformation splits before the arithmetic suffix,
joins the boolean result and leaves all earlier memory accesses in place.
No saved state or resumption is introduced.

Combined with carry, common cases save about 3.44–4.06 ns; large-load cases
can be unchanged. The short path alone loses up to 1.25 ns on measured wide
inputs. A default choice needs workload frequencies or source-derived operand
bounds; do not infer them from this test fixture.

## V/U: remaining memory proof costs

All nine protected-read range guards and the original compiler NULL trap
remain; zero native calls/loops exist here. Preserve real queue/entity pointer
facts through checked interfaces and pointer-field loads to address this
remaining cost, as the earlier checked-task/scalar-view studies showed. Do
not delete emitted guards or declare the private diagnostic objects to be
live runqueues. This prototype does not isolate a nanosecond cost for these
guards or complete the whole-set ranking.

## RT: use the same current object and ordinary load path

`context.py` applies carry and the combined form to your actual
`.build/rt-scheduler-switch-20261015-05/entry-component/component-final.bc`.
Both full objects admit on your `switch-image-03`, in your non-sleepable
native-entry context, with all 135 independent checks/842 write rows. The
normal loader reports 153 functions, baseline 3533/carry 3520/combined 3536 slots.
No physical source prototype changes or helper is added in these two forms.
The full transformed ELFs are retained compressed under
`results/proto-sched-eligibility-body-cost-20261015-01/rt-context-01/`.

Reapply the C++ rule to the current matching-image final module, emit normally,
load normally, and resolve the resulting addresses before the set-wide switch.
The existing direct binding shape is unchanged; no per-call branch, table
lookup, reference operation or switch lock is added by the carry change.
The short form adds only its two scalar width tests inside the body.

This workstream publishes zero real entries. Your 87-entry publication readback is
separate from these body timings. Whole-call epochs, a drain outside the call
path and the rollback journal remain RT's work; an empty stop-machine
publication point alone does not prove old-call completion. Keep installed
count, sampled execution count and this direct-body cost separate.
