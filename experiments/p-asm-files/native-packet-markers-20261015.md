# Registered scalar-packet calls

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---|---|
| Separate registration markers from argument contracts | 7 registered interfaces /10 BusyBox callers; leading243 overlapping paths | WK pending;7 newly compile0→7,0 losses | One ABI family:8,192 KVM result/full-store pairs,4,096 alias cases,0 differences;17 controls |

[Caller pairs and remaining stops](native-packet-markers-20261015-callers.csv),
[interfaces/ranking](native-packet-markers-20261015-interfaces.csv),
[controls](native-packet-markers-20261015-controls.csv),
[counts/identities](native-packet-markers-20261015-counts.csv).
Reuse `ImageTypes`' existing distinction between the function-level `bpf_kfunc`
marker and semantic contracts. Unknown/parameter/value tags, changed pointees,
malformed packets and wrong ABIs still refuse; pointers stay directly checked.

Both compiler arms use identical selected source, support passes and native-data
image/definition. No new registration, image, KOperation or verifier change.
KVM executes the generic C ABI family; original/BPF execution and the1,012-root
admission delta remain WK's measurement. SC retains the exposed
`mmap_action_complete` indirect stop; P retains `do_brk_flags` and the overwide
`try_to_claim_block` binding. V retains caller/pointee contracts.

Compressed raw: `results/p-native-packet-markers-20261015/`. Preliminary scalar-record
export diagnostics and the complete ten-caller pair remain there; no image was built.
