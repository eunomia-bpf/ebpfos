# Stock timed loops at native entries

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Recognize the stock timed-loop fixup in L1's cold context check | **2 helper-call instances cleared;105 entries prepare together;0 new body admissions,0 losses** | One family: **66 native/BPF return/store checks**,0 differences; counter refresh and timed escape retained, all38 context words checked |

The identical108-body object and59-row authority table independently verify
four times at **5,902 instructions**, unchanged1,000,000 limit. Both loaded
copies contain two actual `arch_bpf_timed_may_goto` calls. Old image: all105
candidates refuse `EOPNOTSUPP`. New image: one journal prepares105 and closes
unpublished; an invalid function still refuses. Three emitted-ABI refusals
remain. All103 previously active bindings are included, plus
`dl_clear_root_domain` and `rto_next_cpu`.

**New activations:0.** RT owns switching this exact object. Cold readiness is
not execution through native callers. The family runs separately in both KVM
images; its timeout comparison checks the actually completed prefix. The
three-line L1 change adds no ordinary-call-path operation; no new call-cost
measurement. Verifier, JIT, loop counts, timeouts and escape paths are unchanged.
All5,895 native prototype graphs/tags match. Clang/LLD18.1.3, pahole1.31;
L1 source `887801fc9` follows `e96d53bd8`.

RT handoff: `.build/p-native-binding-bulk-20261014/timed-context/image-02`;
`timed-context/ready/` contains `component.o`, `fields.tsv`, `entry-sites.json`
and `library.bc`. P cleanup had removed two metadata members still consumed by
RT's thin archive; their257,604 retained bytes are restored at the original
paths in [metadata](timed-entry-context-20261015-metadata.csv). Keep them active.
The newer120-body typed-caller rejection, legacy selector CLI mismatch and
initial info-readback failure remain diagnostics, excluded from this result.

[Counts](timed-entry-context-20261015-counts.csv), [functions](timed-entry-context-20261015-functions.csv),
[loads](timed-entry-context-20261015-proof.csv), [journal](timed-entry-context-20261015-journal.csv),
[family](timed-entry-context-20261015-family.csv), [calls](timed-entry-context-20261015-calls.csv),
[ABI refusals](timed-entry-context-20261015-abi-refusals.csv), [inputs](timed-entry-context-20261015-inputs.csv).
Raw: `results/p-timed-entry-context-20261015/`; no whole-image or module batch.

After publication, retired **214,663,168 allocated bytes** from665 completed
raw/build entries; [receipt](timed-entry-context-20261015-retirement.csv). Final
RT image/object, both restored metadata members and two P build roots remain.
Raw citations above are historical.
