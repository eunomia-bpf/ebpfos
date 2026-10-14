# Split scalar record ABI

| Group / rule | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---|---|
| Complete two-word scalar argument/result adapter | 1 interface /10 roots | 2 (3→5), no losses | WK pending | Generic family:16,384 KVM pairs;24 host controls |

[Caller pairs](native-record-abi-20261014-callers.csv),
[controls](native-record-abi-20261014-controls.csv),
[counts/identities](native-record-abi-20261014-summary.csv).
The historical WK greedy worklist places the setter on841 overlapping BusyBox
paths. Actual entry stores, complete source records and matching-image BTF
establish the split argument; the initialized caller buffer retains both return
words. Pointer-bearing records, incomplete initialization and erased contracts
refuse.189 original functions compare unchanged. No native entry tests.

Owned4-CPU/1GiB KVM registers5,595 IDs (old5,594 plus1, both return0).
All5,594 previous complete BTF graphs match. The generic scalar family compares
native C with its generated adapter,8,192 input/result and8,192 result-only
pairs, both exit0. This is ABI evidence, not BPF execution or caller admission.
Ten caller pairs use frozen140dbc3c1, with only the import adapter and image
changed. `setattr_copy` and `kernfs_refresh_inode` newly compile;
`inode_set_ctime_current` now reaches an unmaterialized tracepoint address.
No budgets, verifier rules, original Linux body or kernel source changed.

WK image `.build/p-native-record-abi-20261014/image-machine`,
SHA`039a293b1d2fd739f6b1ecc4ba127f88b5013dba9473fa5bac14c250e976c5fe`;
[compiler definition](native-record-abi-20261014.def), capture separate.
The retired pahole1.31 executable was rebuilt from its upstream release;
40 retired thin-archive members prevent ordinary replay. Existing complete
native `vmlinux.o` is linked in place, adding the wrapper and one unchanged
registration implementation under distinct local names. Linux performs final
link/BTF/boot construction; canonical IR/BTF/images are never copied.

Compressed raw `results/p-native-record-abi-20261014/` retains all commands,
failed tool/path attempts,24 controls, original-body/full-prototype checks,
KVM outputs and ten compiler pairs. The first family launcher omitted the
required `execution.rc` receipt; the corrected launcher reran both controls.
CSV CRLF failed the publication whitespace check before committing; normalized
LF extracts pass. Raw remains. P owns167 binding/63 ABI stops; SC keeps indirect target closure.
The5,526 run is still pending verifier results. Latest completed BusyBox:
93 own bodies/78 closures of1,012; no new full-cohort admission claim.
