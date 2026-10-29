# Recompute objtool tables after joining AOT and native code

An A1 object passes objtool before image linking. Importing its generated
`.return_sites` and `.ibt_endbr_seal` into the complete image made the final
objtool pass fail with “file already has ... skipping”. A per-object sealing
decision also lacks the native callers and native function-pointer holders.

The AOT linker now retains the JIT's alternatives, jump labels and exception
records, while leaving objtool-generated return, call, static-call, sealing
and ORC tables for the normal final vmlinux pass to rebuild. A host control
runs objtool on the input and merged object, then calls the replacement
through the retained native function pointer. It checks that the final
sealing table does not seal that entry. This is a host linker check, not a
claim that the upstream JIT's output booted.

That control also exposed two relocation sections targeting the same text
section: the cleared native table and a new JIT table. The host linker left
unresolved call relocations in its dynamic output. Reusing the existing
target's relocation table fixes the executed call without changing code.

The failures and repairs are in `results/aotlink-a2/metadata-*.log` and
`focused-objtool*.log`. [AGENTS.md](../../AGENTS.md) owns the evidence and
static-checking rules; [the AOT tools](../../tools/aot/README.md) own this link.
