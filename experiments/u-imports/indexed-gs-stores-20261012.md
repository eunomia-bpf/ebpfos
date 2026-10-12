# Indexed stores to original CPU globals — 2026-10-12

The generic compiler rule now retains variable indices in GS immediate and
register stores to globals bound to the original typed CPU area. The original
`__bpf_local_storage_insert_cache` changes from a GS MOV64 store binding refusal
to compilation in a pair with identical unrelated headers. Its standalone
KVM load stops at object opening because the real
`resilient_queued_spin_lock_slowpath` callee is missing. Its own body is
**unmeasured**, with **zero original admission gains**. WK's next containing
measurement is pending. [CSV extract](indexed-gs-stores-20261012.csv).
Annotations: **0 added / 1 total**.

The rule uses the existing image binding of a source global to its original
CPU symbol and section offset. It preserves every variable GEP term, including
signed indices. The symbol and constant field displacement go into the
existing instruction payload; the operand retains only the original variable
byte adjustment to the section template. The source instruction still
performs one GS MOV. CPU selection is not moved earlier, and the source's
preemption and interrupt operations remain in place. No kernel instruction
descriptor, verifier analysis, budget, source check or mask is added.

An initial candidate left the symbol offset in the template operand. KVM
rejected both source families before execution: `dereference of modified
percpu_ptr_ ptr R1 off=142008 disallowed`. The corrected rule separates that
constant displacement from the variable terms. The stock helper still rejects
nonzero or unknown template adjustments; this change supplies no general
indexed-access proof. The original lock array's signed counter bounds and
pointer-value lifetime remain obligations. No field span is granted to an
unbounded store. Unknown pointer writers remain conservative, and inferred
field nullability is unchanged.

**33 host controls** pass: 14 indexed-global cases and 19 existing formal and
loaded-pointer store cases. All four immediate/register widths bind with
their source indices intact. A bounded index and a source-guarded index are
retained; ordinary globals, unbound CPU globals, negative constant offsets
and numeric addresses remain unbound. Repeated lowering is stable. The
normalized before compiler refuses the original cache body and both new
source families at their GS instructions. Zone and ring load objects are
byte-identical before and after this rule; their nullable memory/descriptor
failures receive no new admission credit.

Real four-CPU KVM independently admits the source global in both new
families: register stores take **152** processed instructions, immediate
stores **136**, with unchanged limits. Removing the existing source index
condition rejects at **86**, `variable percpu_ptr_ access var_off=(0x0; 0x7)
disallowed`. Removing writer authority rejects at **47**, before the initial
CPU-field store. Both negative programs are load-only and never execute.
The standalone original retains real callee declarations; no placeholder,
native fallback or deleted lock/preemption operation is used to open it.

The same C source runs natively and through the compiler in separate KVM
guests. Register and immediate stores each match **1,024/1,024** complete
records, including return values, inputs, outputs and every neighboring byte.
Each family executes its existing zero-index store path in 128 records and
skips it in 896. All four widths are exercised on each taken path. The source
retains its diagnostic NULL check and index condition. It is compiled at O0
with stack-cell promotion before the normal compiler pipeline so the source
index remains explicit at assembly lifting; the native object uses the same
C source at O0. The native objects are byte-identical across the binding
repair, so their recorded oracle traces are reused, without claiming a second
native execution.

These tests use private CPU storage outside the kernel gitlink; native Linux
uses a private GS window. Installed lock arrays and rejected/unmeasured
original bodies are never executed. Concurrent interrupt/preemption stress
and general retry termination are not established. The compiler remains C++;
Python only prepares tests and collects reports.

The compiler snapshot starts at `3a3f57725ecf`; all four shared-header consumers
are rebuilt together. The existing private L1 image is kernel `c7ce3bb80734`
plus the previously recorded private storage carrier, image
`8a43f55e115292eb409f54402961660538baea37f7d2c7319299bfd3dcd5ad69`,
BTF `fc72bce890faf01fc9976c695b47f79556ccd2076c8965aee7bd6770a08ac958`.
The newer checked-out kernel revision is recorded separately; it is not the
tested image. LLVM is 18.1.3. Canonical native Linux runs separately, and all
image/config identities are retained in the CSV. No canonical IR, BTF or
image is copied, and no whole-image batch is run.

Raw: `results/u-indexed-gs-stores-20261012/`, including compressed native and
KVM outputs, initial rejected candidates, final verifier/JIT logs, compiler
source/products and recipes. The initial candidate headers in the archive
are reconstructed from the frozen before source and recorded edits; its
actual compiled products and rejection logs are retained. An initial host
declaration used a typedef graph that did not match the native field graph;
using the exact native declaration corrected that diagnostic fixture before
execution.

Regressions were checked first: WK records no new admitted U losses; DMA's
remaining sentinel walk still lacks a proved bound, and both historical
remote CPU-offset failures remain unresolved. Zone already compiles but
rejects nullable formal memory; ring rejects its nullable descriptor array.
NULL construction initialization and unproved allocation writers prevent a
non-null field promotion. Those producer/publication facts remain the next
memory-model work, with no blanket annotation added.
