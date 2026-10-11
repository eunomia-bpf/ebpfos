# Non-callable instruction descriptors exhausted the callable registry

The [user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
first loaded no BPF program: its descriptor was unregistered, and an
`initcall_debug` KVM boot recorded `window_register` returning `-7` (E2BIG).
The L1 substrate counted ordinary proof services and KOperation IDs in the
same 256-entry kfunc set despite already having a separate descriptor table.

The repair stores descriptor flags in that table and keeps each registry
bounded at 256. Combined discoverable identities can exceed the former mixed
256; per-program descriptor, instruction and state limits stay unchanged.
Both replacements publish only after successful allocation; hook filters,
module relocation/lifetime and ordinary-call refusal remain checked.
The focused ordinary-call-to-KOperation negative control rejects with EACCES.
Raw initial boot/load failures and repaired guest controls are retained under
`results/p-user-window-20261011/`. This is substrate registration, not a
whole-image admission gain or a reason to raise verifier budgets.
