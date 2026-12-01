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
`focused-objtool*.log`. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the evidence and
static-checking rules; [the AOT tools](../../tools/aot/README.md) own this link.

The larger October 29 A2 link exposed native `.discard.annotate_insn` entries
for instructions already replaced. Final objtool rejected an annotation of
type 8 at a stale offset. Remove those records with the old code, alongside
the native patch records. The same image's `bug_entry` is 16 bytes, including
its format field; assuming the older 12-byte layout corrupts compaction.
Use the native BTF layout. Retained code also references retained BUG records:
when compaction moves a record, retarget its symbols and relocations. The
upstream x86 decoder supplies the instruction end for PC-relative fields;
an immediate after a displacement makes the bias eight bytes rather than
four. The host regression executes both forms after compaction. Failed links
remain in `results/aotlink-a2/jit-pilot-build-v2.log` and
`pilot-link-diagnostic-*.log`; the completed A2 image supplies KVM evidence.

The October 29 [A1 native-patcher control](../../experiments/aot/a1/analysis.md)
repeats the table duplication in a module containing four real JIT exports.
The combined module objtool refuses the per-object tables. Using the same
production replacement path preserves native entry padding and regenerates
the combined tables; KVM then passes all seven alternatives, static-key and
static-call checks. Raw failure: `results/aot-a1/patch-probe.log`; completed
control: `results/aot-a1/patch-probe-3/`. This adds real kernel-patcher evidence
to the earlier host control without changing its original scope.

The October 29 A3 census exports also expose existing `EX_TYPE_BPF` records.
Their fixup field holds the faulting instruction length and destination
register offset; it has no code relocation. Objtool must model continuation
after that instruction, and both the build-time and module exception-table
sorters must preserve this scalar while relocating ordinary fixup addresses.
Host controls exercise mixed records and objtool's real ELF reader. They are
not evidence that the corrected full image has booted. Failed exports remain
under `results/aotall-a3/abi-export/`.
