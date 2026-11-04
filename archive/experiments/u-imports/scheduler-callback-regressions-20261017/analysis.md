# Corrected scheduler callback linkage replay

**Advanced 10, admitted 0, lost 0. Scheduler linked in place: gain 0.**
The manifest-aware correction inherited from SCH now has fresh KVM evidence
for all ten complete scheduler graphs. Three previously admitted scheduler
controls remain admitted. This closes the outstanding replay/verification
step in [SCH's handoff](../../../../experiments/sch-file-link/callback-linkage-20261017/analysis.md);
it adds no field invariant, complete admission or live entry replacement.

Two real four-CPU/4-GiB KVM boots make 23 load attempts: the three admitted
controls first, then ten before/after pairs. All ten baselines reproduce
`callback function not static`. The corrected linker removes that first stop
in all ten graphs. Nine now reject a code-pointer store with
`stored value is not a BTF pointer`; find_lowest_rq rejects the FUNC_PROTO
argument of cpupri_find_fitness. Rejected programs are not executed.
[Paired verdicts and actual stop PCs](functions.csv),
[regressions](regressions.csv), [counts](counts.csv).
These are fresh verdicts for the final manifest-aware linker, not additional
advances beyond SCH's earlier ten-root result for its preceding version.

All eleven manifest/address-linkage host controls pass. The ten new field-write
tables exactly match the archived tables. Source units and companion compiler
tools are the frozen SCH inputs; this is not a current-main compiler result.
The actual tools, images and input archives are identified in
[identities](identities.csv), with [graph/object hashes](preparation.csv) and
[host controls](controls.csv). No source or kernel implementation changed.

The earlier fair_server_init mismatch has been narrowed. With the type image
restored, executable LLVM instructions and metadata are identical after
excluding the ModuleID path. All 31 ELF sections match except `.BTF`:
972 bytes differ in 508 of 10,723 type records, including reordered type
references. This does not establish semantic equivalence of BTF graphs.
The first replay without the type image also changes entry instructions and
introduces private map storage; it is a different input and remains separate.
[Section comparisons](elf-sections.csv); complete BTF differences and the LLVM
diff remain in raw output. Fresh KVM loads above establish the corrected
objects' actual stops without assuming byte-identical replay.

A BPF callback address is not a typed native Linux callback address. The
remaining code-pointer stores need checked native code identity, prototype
and lifetime; data-field write permission alone cannot justify accepting
PTR_TO_FUNC. No such permission or trust relaxation was made. New hints from
inference/Linux annotations/proposals: 0/0/0; read promotions: 0. Field PoC #1
and complete retry PoC #3 remain unaccepted. Newly verified and replaceable
in place gains are 0 for whole image, scheduler and BusyBox. No new runtime
check or per-call cost was introduced; execution and timing were not measured.

The admission image is Linux 7.1.8 build 6 with the existing generic typed-store
and compiled-global argument checks, unchanged one-million-instruction budget
and inherited 2,048-subprogram ceiling (upstream 256). LLVM is 18.1.3,
BPF target v4. This is not an upstream-stock whole-closure claim. No whole-image
batch ran.

Raw commands, full verifier/loader logs, serial output, guest bundles,
exact objects and pre-load field-write tables are retained under
`results/u-scheduler-callback-regressions-20261017/`. The complete reconstructed
build is archived and every archived file was checked against its live hash;
[archive identity](archive.csv). The borrowed original SCH archives and canonical
images are retained. After commit `0260e23f9` was pushed, the archive SHA and all 3304 live files were checked again against the archive before removing the owned build (854,918,978 logical bytes). Remaining U build directories: 0. Compressed raw evidence and the checked replay remain; no borrowed or foreign output was removed.
