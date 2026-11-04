# Byte and halfword GS exchange-and-add — 2026-10-12

The generic compiler rule and L1 instruction descriptors now support unlocked
GS XADD at **8, 16, 32 and 64 bits**. The original node increment and decrement
bodies newly compile in a same-image compiler pair. Their scoped KVM loads
still reject a nullable incoming node argument before reaching CPU storage;
**zero original admission gains** are claimed. WK's next containing
measurement is pending. [Extracted results](narrow-gs-xadd-20261012.csv).
Annotations: **0 added / 1 total**.

The existing stock proof selects the original typed CPU object and checks an
exact-width load, addition and store. It returns the zero-extended old value,
leaves scratch register 6 equal to the full input plus old value, and clears
register 3. Native execution retains one unlocked GS XADD at the source
selection point. Byte/halfword MOVZX instructions establish the old-value
extension, and LEA establishes the scratch sum without changing XADD's flags.
LLVM declares the scratch clobber. The byte/halfword encodings fit the
existing 24-byte descriptor bound. Wider encodings and proofs stay unchanged.
There is no early CPU selection, native helper call or second memory access
inside the emitted effect. The source's preemption and interrupt operations
remain in place; concurrent interrupt/preemption stress was not run.

The LLVM MC decoder accepts the byte register constraint and halfword form,
checks the decoded width/operands, and binds only the original unlocked GS
instruction. Narrow ordinary, LOCK and FS forms retain their existing
requirements. Descriptor lookup and writer accounting carry the same width;
the source amount grants no stored-pointer fact. Numeric templates, wrong
address spaces and negative offsets remain unbound. No verifier analysis,
argument contract, budget, NULL check or field nullability is changed.

The **92 host controls** comprise 13 narrow decoder/footprint controls, ten
existing/extended GS XADD controls, 19 pointer-store controls and 50 arithmetic
controls. Exact field widths and repeat lowering pass. The old compiler fails
the byte control. Existing wide controls are retained. The same-source
32/64-bit load object is byte-identical before and after the compiler change.

The final before snapshot uses the same unrelated committed headers as the
new compiler and differs only in the three compiler-rule files. Its six
selected states match the first before arm; its wide load object and tables
are identical to the ones already measured in KVM. Those exact artifact
results are reused, with no claim of another execution. An initial normalized
check omitted its narrow output directory; only that failed stage was retried,
and its original failure remains in raw logs.

Real four-CPU KVM yields **92 load controls: 64 admit / 28 reject**, with no
failed expectations. The twelve added narrow cases have two valid admissions
and ten refusals: absent/another function's authority, NULL and read-only
templates, and partial pointer accesses. Negative programs never execute.
The unchanged source NULL check protects the differential's nullable input.
The new source program admits at **158** processed instructions, versus
**128** for the unchanged wide source control, with the independent source
global retained; limits stay unchanged.

The same C source compiles for eBPF and native Linux, run in separate KVM
guests. The new four-width source control matches **1,024/1,024** complete
records across four CPUs, including wrapping narrow additions, returned old
values and every neighboring byte. Both old/new compiler arms of the existing
wide control also match **1,024/1,024** native records each. A further
instruction-family differential matches **4,096/4,096** direct descriptor
records, covering all four widths, zero/high-bit/wrapping inputs, full-width
old-value extension, the scratch sum, cleared register 3 and seven sample
fields. These controls use private CPU storage outside the kernel gitlink;
native Linux uses a private GS window. No actual kernel counters are executed
through the test programs. The direct cases catch incorrect upper result bits
that a source's later truncation could hide.

Six selected originals were compiled with real source bodies. Only
`__inc_node_state` and `__dec_node_state` change from uncompiled to compiled.
Their own-body loads reject `R1 invalid mem access 'mem_or_null'` after nine
processed instructions, before the CPU-field load. `__mod_node_page_state`
and `__console_rewind_all` already compile with the previous variable-GS rule.
`mod_node_page_state` still stops at GS byte compare-and-exchange;
`__bpf_local_storage_insert_cache` still needs its indexed GS pointer store.
The recorded blocked-root counts overlap and are not admission predictions.

WK's containing check of the preceding writer repair `55087ba38` confirms
[six-hub delta 0/0/0](../../archive/history/wk-runs/wk-hubs-20261012T060139233292Z.md).
Zone already compiles and rejects nullable memory access; ring rejects
arithmetic on its nullable untrusted descriptor. No source descriptor NULL
check or writer-complete non-null publication fact has been established, so
that read remains nullable. Both priority admissions stay open.

Kernel **0243138642ac** was pushed to its tracked `ebpfos/v7.1.8` ref before
the parent gitlink. The first push accidentally created remote `main`; the
commit was then pushed to the tracked ref and only the accidental ref was
removed with an exact expected-value lease. Final remote state is retained
in the compressed repair record. Uncommitted verifier work from another lane
was left untouched and is absent from both measured images.

LLVM **18.1.3**, canonical configuration **758a32380d2a** byte-identical to the
published input, frozen committed compiler headers plus these changes.
Private differential image **e8ac7d8ba644**, BTF **78d6bec53978**; separate
canonical native image **b068d04e3e74**. After private checks, those image/BTF
artifacts were moved into an immutable private-image directory. Removing the
private carrier and rebuilding yields fixture-free product image
**00e0f3a3c79**, BTF **f07841854a1b** at
`.build/u-narrow-gs-xadd/image/`. It is offered to WK for a matching descriptor
measurement. Real KVM boot admits four load-only width controls through the
original CPU accounting field; they never execute counter writes. Full
identities and those product startup verdicts are in the CSV.
Canonical IR/BTF/images were neither copied nor rebuilt in place; U ran no
whole-image batch.

Raw `results/u-narrow-gs-xadd-20261012/` retains compressed build/control logs,
separate native/private/product KVM output, scoped source failures and
`source-and-products.tar.gz` with selected inputs, frozen compiler sources,
tables, executables and recipes. `shared-compiler-binaries.tar.gz` retains the
actual reused compiler binaries behind the product-directory symlinks.
The source archive includes the exact descriptor
source and private carrier source, not images or canonical inputs. Field
publication/lifetime inference, nullable core entry arguments and the
remaining CPU operations stay open.
