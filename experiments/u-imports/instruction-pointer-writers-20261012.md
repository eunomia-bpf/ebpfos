# Write destinations returned by single-instruction operations

The compiler now recovers a write destination's native BTF layout when a
single-instruction operation returns a pointer in a full-width integer LLVM
register. This fixes the missing `task_struct.pagefault_disabled` write entry
in original `copy_from_kernel_nofault`. Its unchanged BPF object clears that
store rejection, then rejects the first fault-tolerant read for a possibly
NULL source passed to a trusted pointer argument. **Zero original admission
gains; the containing WK check is pending.**

The input failure is WK's [candidate two-hub check and CSV](../../archive/history/wk-runs/wk-hubs-20261012T084209029686Z.md):
`pointer store: field authority missing for func#1 type=45190 off=2028 size=4`.
That earlier run used image `8d816ff92c1c8ea12dde7fe1a0289eddcc2b34734b5a0fea92ad353683c4a87f`.
This lane's later scoped pair uses the refreshed V candidate described below;
it does not attribute a whole-image delta across those contexts.

The generic C++ rule follows only a lossless address-space-zero integer-to-pointer
conversion from the described r0 result. It checks the actual native FUNC,
pointer return, argument count and argument widths/types. Aggregate result
slot zero denotes r0; other outputs, ordinary calls, missing descriptions,
scalar returns, narrowed registers and intervening integer arithmetic do not
identify destinations. Existing field extraction checks exact member offsets
and widths; padding, partial pointer slots, negative/outside offsets and other
address spaces retain their refusals. Both counter stores identify the same
four-byte field and deduplicate to one entry under the actual source function.

This is source write-set extraction before loading. It supplies no pointer
value, non-null assumption, modeled lifetime or stored-value permission. The
existing L1 checks still require the real destination pointer and this exact
function's field authority. Executable instructions, source comparisons,
interrupt/preemption behavior and verifier budgets are unchanged. Pointer
NULL stores through this destination contribute to the existing field facts;
all effective nullability remains conservative. Annotations added **0**, U
annotation total **1**.

Fifteen new host controls and thirty-one pointer-field compatibility controls
pass. Both priority source units, `__mod_zone_page_state` and `_prb_read_valid`,
retain byte-identical scalar tables, load tables, pointer tables and nullability
facts on their original matching image. No field read is promoted. Zone's
nullable formal and ring's nullable descriptor/publication state remain open;
this rule establishes neither phase nor constructor completion.

The primary KVM comparisons are recorded in the [CSV extract](instruction-pointer-writers-20261012.csv):

| Same object, changed write table | Before | After |
| --- | --- | --- |
| Original nofault body with real callees | Reject missing authority, 23 processed | Reject possibly NULL fault-read input, 34 processed |
| Balanced instruction-result counter fixture | Reject missing authority, 46 processed | Independently admit global body, 86 processed |
| Fixture field assigned only to diagnostic caller | Reject missing authority, 46 processed | No authority inheritance |

The original pair preserves the complete actual initializer data closure and
real `copy_from_kernel_nofault_allowed` and `do_no_restart_syscall` bodies.
The diagnostic caller uses the image-gated buffer-size rule with a variable
count of zero or one and initialized one-byte arguments. The independent
body is checked over its entire emitted contract. No original body is executed.
Earlier attempts remain in raw: omitted real initializer/callee dependencies
stopped object opening; omitting the driver's image environment left its count
unbounded and stopped verification before the body. The final pair repairs
these preparations with complete source data and WK's actual environment.
Neither preliminary stop is counted as a field-rule result.

One representative differential runs in two separate four-vCPU KVM guests.
Both execute the same C counter-update body. A test-only C++ fixture reuses
the actual current-task instruction emitted from the original Linux body;
it adds no write table or pointer assumption. The eBPF arm updates and restores
the actual calling task's `pagefault_disabled`; the native Linux arm runs the
original GS MOV against a private pointer slot and private pointee. Across
four CPU affinities and 256 input records each, **1,024/1,024** complete records
match: baseline zero, inside one, restored zero, unchanged input/reserved
words and zero reported errors. The global source function admits independently,
and its JIT bytes are retained. This tests the instruction-result/scalar-store
family; it does not execute native kernel nofault copying, fault recovery,
interrupt/NMI handlers or construction/publication paths.

Raw: `results/u-instruction-writers-20261012/`, compressed guest consoles,
commands/output archives, verifier logs, source snapshots, selected generated
IR/objects/tables, host controls, differential records and identities. No
canonical IR, BTF or image was copied. Only scoped source units were compiled;
WK retains the sole whole-image run. Actual identities:

- LLVM: Ubuntu **18.1.3**; compiler source snapshot `c3d1faf164b6d25bd6f8715f4b3644dc2cc904f1`
  with this field-extraction change; core driver/type pass built from that
  committed snapshot, other effect products frozen from the preceding U step.
- L1 candidate image: `b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236`;
  companion BTF/vmlinux: `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`.
  The private V image is identified by these actual bytes, not by claiming
  they are a fixture-free committed kernel revision. The actual local field
  type ID is **45204**, offset **2028**, width **4**.
- Separate native Linux image: `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
- New field tool: `c681033b442a453a17675e93f73974e4364fde2a6248a704d24255aebf2080fe`;
  previous tool: `f2c2b400278e7d7d97a6297bcba561b578f03ba425b8c252757fdc0c72c553a4`.

`identities.json.gz` records the actual core/fixture ELF, driver, type pass,
other tool products and table hashes. Each before/after load uses the identical
ELF, loader, image and companion BTF; only its field table changes. Kernel
source and gitlink are unchanged by this step. The next WK containing check
must confirm the removed store stop and measure remaining original barriers.

WK follow-up: [containing check/CSV](../../archive/history/wk-runs/wk-hubs-20261012T095558618097Z.md) has six-hub delta 0/0/0 and no regressions; nofault is unchecked on its old image. Its source write table exposed the missing pre-lowering producer description. The [source-analysis repair/CSV](source-instruction-writers-20261012.md) fixes that generic stage gap, with fresh KVM source tables and differential evidence; its next containing measurement remains pending.
