# Original-area CPU effects, 2026-10-11

Four-vCPU KVM; L1 kernel `36cb76d35`, LLVM 18.1.3/pahole 1.31,
unchanged limits. The compiler binds original variables to one native section
root plus their exact offsets; field authority uses that same root. Reads,
immediate/register stores, arithmetic and logical effects retain their single
GS memory instruction, widths and source flags. No instance storage is added.
The root view is now default in the x86 L1 build; the tested explicit
`VMLINUX_PERCPU_LAYOUT=1` selects the same view.

| Rule | Canonical functions independently admitted | Differential |
| --- | --- | --- |
| Original-area bindings and field writes | `bpf_preempt_disable`: 9 instructions, two globals; WK increase pending | Five instruction families, 5,120/5,120 complete private record effects match separate original Linux |
| Non-null field obligation for existing current-task helper | Load-only: valid task store admits; NULL and maybe-NULL stores reject | No task/preemption state executed |

[77 instruction verdicts/messages](percpu-area-effects-20261011-verdicts.csv),
[11 final slot cases plus 18 earlier verdicts](percpu-area-effects-20261011-slots.csv),
[nine focused compiler cases](percpu-area-effects-20261011-selected.csv),
[five differential counts](percpu-area-effects-20261011-differential.csv),
[image/tool identities](percpu-area-effects-20261011-identities.csv).
`_prb_read_valid` emits but unresolved callees prevent opening its object.
`copy_from_kernel_nofault` retains its incoming-register barrier;
`_raw_spin_trylock` retains its linked-call ABI barrier. None receives admission
credit. No U whole-image run occurred.

## Counterexamples and chosen repairs

Raw **`results/u-percpu-area-effects-20261011/`** retains every attempt;
[stage ledger](percpu-area-effects-20261011-stages.csv) cites each subdirectory.
`first/` duplicated old/new descriptor registrations: 60 required positives
failed. `registration/`'s real initcall trace shows `arithmetic_register=-7`
(`E2BIG`). Registering only the inventory's ABI restores 77 correct verdicts,
without raising capacity. `repaired-registration/` also matches 5,120 records.

`slot-counterexample/` lacked mounted sysfs and has **no verifier verdict**.
`slot-counterexample-sysfs/` then admitted NULL into `current_task`, followed
by its non-null helper and a priority write (8 processed instructions).
**Never executed.** `slot-final/` rejects that store; `slot-checked/` adds a
valid task-store positive and maybe-NULL negative: **3 admits / 8 rejects**.
**One annotation** in kernel's separate `field-obligations.tsv`, at field level,
adds a checked non-null store obligation without promoting ordinary reloads.
[Three initializer diagnostics](percpu-area-effects-20261011-initializers.csv)
retain the original `init_task` binding and NULL/integer refusals. Tool exit
zero means binding withheld, not verifier rejection. `final/` rechecks all
77 forms and executes the five families against `final/native/` separately.

The candidate has the earlier private 32-byte CPU sample carrier and shared
locked-bit edits; snapshots and hashes are retained, with no effects attributed
to unrelated edits. Comparisons cover four CPUs and 256 seeds per family,
including neighbors and flags. They establish neither concurrent atomicity,
invalid-pointer fault fidelity, general lifetime/phase proof nor WK gain.
Raw is compressed and retained; no canonical IR/BTF/image was copied.
