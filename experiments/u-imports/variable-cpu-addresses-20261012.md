# Preserve variable GS address operands — 2026-10-12

| Rule | Original functions newly admitted | Differential |
| --- | --- | --- |
| Bind loaded/formal GS addresses without removing their variable pointer arithmetic. | **0**. `__mod_zone_page_state` and `srcu_notifier_call_chain` now emit in the scoped compiler pair; WK containing measurement pending. | **1,024/1,024** records match separate native KVM, including the source's zero-index check and skipped nonzero indices. |

The compiler previously required every GEP between a loaded/formal pointer
and a GS instruction to have a constant displacement. It now retains the
variable pointer expression as the operation's operand, while peeling only
outer constant field displacements into the existing descriptor payload.
The source's index, arithmetic, NULL behavior and conditions stay intact.
The existing stock `this_cpu_ptr` proof must still establish an actual
non-null, qualified template root; the subsequent access must pass bounds,
field authority and stored-value checks. Unknown variable destinations grant
no field span. Numeric roots, global roots requiring the separate image
binding, wrong address spaces and negative constant displacements remain
excluded. No new kernel operation, pointer fact or annotation is introduced.
Annotations **0 added / 1 total**.

Native execution still performs the original single GS read, store or RMW
at the source instruction. The compiler retains the original address
calculation; CPU selection is not performed early or cached. Preemption and
interrupt exclusion remain the source's responsibility. The proof calls
the existing helper; it does not change that helper's root restrictions.
[Rule location](../../docs/idioms/per-cpu-pointers.md).

The old compiler stops the real zone body at `MOV8rm`/`MOV8mr` and the real
SRCU notifier at `INC64m`. Both emit with this rule. The notifier source still
has its real callback declaration, so this is compilation evidence, not an
admitted closure. A real KVM zone load rejects at **12** processed
instructions: its nullable memory formal is dereferenced before the CPU
reload. This earlier frozen type-pass context does not establish WK's current
argument contract or a CPU-field verdict. The source's unchecked CPU producer
and unrestricted counter index remain unresolved; the original never executes.

The fresh ring object is byte-identical to the preceding CPU preparation
repair, including all six real callees. Its real KVM load still rejects at
**32** processed instructions on arithmetic through `desc_ring.descs`, which
is an untrusted maybe-NULL pointer. Source checks on optional record buffers
do not check that descriptor array. Scoped writer queries retain the dynamic
ring's NULL construction initializer, the static ring's object initializer
and `prb_init`'s unproved formal values. `setup_log_buf` checks all three
allocations before initialization and publishes afterward, but a general
construction/publication proof is still required; these scoped observations
are not an image-wide non-null fact. The zone writer queries likewise retain
unproved allocation values. No blanket non-null annotation is added.

Nineteen store-binding controls and fifty arithmetic compatibility controls
pass. The representative generated LLVM source uses the same GS expression
in both arms; only the template handle differs. The BPF arm reads Linux's
original CPU-number field at offset **81,960**; separate native Linux uses
private GS test storage. Each of four CPUs has 256 records, with 512 checked
zero indices and 512 skipped nonzero indices; five input words stay intact.
The control admits at **18** processed instructions. Removing the source
index check rejects at **11** (`variable percpu_ptr_ access ... disallowed`);
passing NULL rejects at **12** (scalar instead of a per-CPU pointer). Both
negative programs are load-only and never execute. The old compiler cannot
emit the same checked source, so the differential exercises this new binding.

LLVM 18.1.3; preceding frozen U compiler plus this header change, all four
header consumers rebuilt together; unchanged fixture-free L1 `35c68d729ed4`,
image `1d1d9af62b94`, BTF `ed0d10932447`. Native canonical image
`b068d04e3e74` runs separately. [CSV and full identities](variable-cpu-addresses-20261012.csv).
No whole-image batch, canonical input copy or kernel change was made. WK's
completed containing check of the preceding `83ff19e9c` writer repair has
six-hub delta **0/0/0**; it predates this rule.

Raw `results/u-variable-cpu-addresses-20261012/` retains compressed compiler
logs, zone/ring and negative verifier logs, both differential outputs and
`source-and-products.tar.gz`. Initial family preparation lost the reader's
debug record when replacing its body; libbpf refused missing function info
before verification or execution. Restoring that record fixes preparation;
the initial source/products and guest output remain separate. An initial
zone result assertion expected whitespace in compact JSON; the actual
rejection was retained and the extraction corrected.
