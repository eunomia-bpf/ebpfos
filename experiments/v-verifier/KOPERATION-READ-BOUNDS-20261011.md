# KOperation read bounds, October 11

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Extend scalar-reader ABI to decoded KOperation reads: withdrawn | 0; three real prototype changes, no WK admission credit | Existing bounded ABI: 8,192 separate native/eBPF pairs, zero differences. Candidate: rejected before execution. |
| MC-derived input-extent regression controls | 0; repeated candidate withdrawn | Retained bounded ABI: 8,192 separate native/eBPF pairs match all six words; size-zero candidate rejects before execution. |

WK `111520` reports unsized first arguments for `csum_partial`,
`__siphash_unaligned` and `__hsiphash_unaligned`. Focused `115921` stages
plus frozen-header baseline/candidate builds preserve their IR instructions
and executable bytes, but the candidate's read-only void argument has size
zero. Scoped host recovery uses C6 BTF only; no C6 guest runs here.
L1's `bpf_ebpfos_x86_zeropad_mov64` requires eight bytes. The same
guarded generic control passes with its original bounded prototype and
rejects with the candidate (`mem_size=0 off=0 size=8`). The compiler change
is withdrawn. The new 13-case host regression passes the retained compiler
and fails the candidate; existing primitive-memory controls also pass.

The positive control uses approved L1 image `abcf8e9b6` (Linux 7.1.8),
separate canonical native Linux, LLVM 18.1.3 and BPF v3. It checks mapped
private scalar words; it does not establish arbitrary-address fault behavior.
Earlier missing-driver, license-collision, void-size and nullable-input
failures remain raw. WK `111520` still admits all four historical V repairs;
no independent whole-image batch ran. [Key CSV](KOPERATION-READ-BOUNDS-20261011.csv).

Raw `results/v-koperation-readers-20261011/` is compressed as
`results/v-koperation-readers-20261011.tar.gz`, with compiler/header snapshots,
selected source units, commands, KVM logs, selected WK rows and payload hashes.
Canonical IR, BTF and images are referenced in place.

Archive SHA-256 `d812d92a92a98dab4eceef8b66e698060a0644799e581922d1b89846313312ed`; 455 payloads, 23555333 bytes. Frozen WK stage plugins are referenced by their retained archive in `identities.json`.

The repeat uses `results/v-koperation-read-profile-20261011/`, compressed as
`results/v-koperation-read-profile-20261011.tar.gz`. Two scoped hash bodies
again change only prototype tags; no original-body loads or WK gains are
claimed. The existing regression now includes two actual MC-lifter controls
(15 host cases total), retaining the eight-byte pointee and excluding a void
promotion. The withdrawn candidate fails the suite. Final KVM control: 8,000
distinct six-word tuples, 28 processed verifier instructions. Same LLVM/L1
and separate-native image identities as above; key data joins the adjacent CSV.
