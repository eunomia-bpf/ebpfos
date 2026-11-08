# Native assembly write footprint

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain complete MC writes independently of an unbound stored register | Withheld: actual scheduler caller refuses the source-domain proof; 0 changed effects or closed call sets | Host compiler diagnostics only; no KVM or native/eBPF differential |

The scoped C++ check decoded `__switch_to_asm` from the canonical native
image in place and checked only its `__schedule` caller (instruction 625).
Both arguments have complete 2,368-byte source domains containing BTF
identities **228, 54422 and 54423**; the tail prototype selects **54422**.
The candidate refuses to discard the other identities. A complete instruction
write footprint does not establish propagation of the tail body's writes
across these source domains. All product edits were removed.

APIC remains the leading SC binding (8,915 compiled closures blocked in WK
`035509`); clock read blocks 8,910. These overlapping counts are existing WK
rankings, not predicted gains from this check. WK remains the only full run.

Raw: `results/sc-native-write-footprint-20261010.tar.gz` (`scoped.jsonl`,
`command.json`, withdrawn patch and diagnostic sources/build logs).
[Key data](native-write-footprint-20261010.csv). The raw command notes the
earlier draft controls and the logging-only driver edit after the scoped run.
