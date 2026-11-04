# Restore indexed original CPU arithmetic compilation

The sole compilation loss in WK's completed `115821Z` comparison,
`account_system_index_time`, compiles again in a scoped compiler pair.
The prior compiler refuses its GS ADD64; the repaired compiler retains the
original signed index and binds the existing instruction to the typed CPU
area. The original's actual KVM load still rejects an unbounded index at
**17 processed instructions**. This recovers compilation, with **zero
original admission gains**. Next containing WK measurement is pending.
[Named WK loss](../../archive/history/wk-runs/wk-20261012T115821Z-completed-name-delta.csv),
[key data](indexed-cpu-arithmetic-20261012.csv).

The source sign-extends its `i32` index, forms
`kernel_cpustat.cpustat[index]` and performs one unlocked GS addition. A finite
object-range analysis cannot resolve that index. The old arithmetic fallback
then refused the global root, although the compiler already had a checked
original-layout binding for indexed stores.
[Arithmetic lowering](../../tools/componentizer/idioms/percpu_effects.h) now
reuses that binding: constant symbol/field displacement stays in the existing
instruction payload and every original variable term stays in the pointer
operand. Exact finite source choices retain their existing dispatch. Bounded
but nonfinite, multiple-index and unresolved source choices use the same
pointer fallback. Unbound/mismatched areas, wrong address spaces, numeric
roots and missing descriptors remain refused. No index bound, NULL condition,
field authority, pointee lifetime or argument range is invented.

The representative source exposed a second compiler refusal before CSE:
read/write memory constraints contained two identical GEP instructions.
[Constraint binding](../../tools/componentizer/idioms/percpu_local_effects.h)
now accepts their exact operand/type/flag equality. Different offsets and
distinct volatile-index loads still refuse; loads/calls are never equated
merely because their objects may alias. The initial failed preparation and
its duplicate-address IR remain compressed. The final differential uses the
original duplicated address expressions and this generic repair.

Native execution keeps the same single GS arithmetic instruction at the source
site. CPU selection is not moved earlier or cached across calls. Preemption
and interrupt exclusion remain the original source's responsibility. The
ordinary proof still calls stock `this_cpu_ptr`, checks its unmodified template
root, then checks field access and exact write width. The compiler's ability
to emit an operation does not establish that proof's admission.

Raw: `results/u-system-index-regression-20261012/`, compressed. Only one
canonical function is extracted; two small instruction-family sources are
compiled separately. Canonical IR/BTF/images stay in place. Tool sources are
frozen from `57a4d8cc7514`, plus these two headers; the comparison changes the
binding pass while sharing the other compiler products. All four CPU-header
consumers build. **54 source forms and 558 compatibility assertions** pass.
`source-and-products.tar.gz` retains small selected inputs, host controls,
orchestration, emitted objects and field tables. Logs retain exact commands
and return codes. A final type-check ordering correction produces
**byte-identical** core, positive and negative objects; the actual KVM objects
remain the tested final compiler outputs.

The fixture uses an original zero-index branch around GS ADD64, its ZF result
and unchanged neighboring bytes. The existing private per-CPU carrier image
`8a43f55e1152` admits it at **156 processed instructions / five states**.
All **1,024** complete input/output/return records match a separately booted
native Linux image `b068d04e3e74`, across four CPUs. They include **512 updates,
512 skipped nonzero indices, 64 zero results and 144 wrapping additions**.
This executes private instruction-family storage, without executing Linux
time accounting, preemption-state changes or either priority hub. No new
kernel fixture or kernel change is built.

Removing only the fixture's index check still compiles and rejects at
**85 processed instructions**:
`variable percpu_ptr_ access var_off=(0x0; 0x38) disallowed`.
It is load-only and never executed. The actual original is also load-only,
on the fixture-free candidate image `537ff7025036`: its signed index survives
to the verifier, which reports
`math between percpu_ptr_ pointer and register with unbounded min value is not allowed`.
The restored object has 24 entry/body instructions; this is neither an
independent body admission nor a closed call graph.

`__mod_zone_page_state` and `_prb_read_valid` still need their source pointer,
CPU-allocation and construction/publication proofs. No annotation is added;
U's manual product annotation total remains **1**. No whole-image batch ran.
