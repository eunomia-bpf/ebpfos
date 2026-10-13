# Required output memory

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Extend the existing required-memory contract to a bounded store that dominates every return | Pending WK; 33 additional contracts in 31 rejected functions, including 20 beyond the read rule | 2,048 separate-native KVM pairs, zero differences; 1,240 distinct results |

This extends U's shared rule at the coordinator's direction. NULL-sensitive
and conditional stores remain excluded. Only the checked entry requirement
changes; source instructions, extent, write permission and stored-value checks
remain intact. No LLVM assumption, kernel change or KOperation is added.

Scoped call and full-object typing preserve instructions and existing contracts;
typing is idempotent. All 135 shared controls pass. The existing generic control
now includes a pure output writer: its baseline rejects `mem_or_null`, while
the candidate verifies five globals at 334 processed instructions. Maybe-NULL
and short callers reject at 15 and 7 instructions, executing zero BPF cases.

LLVM 18.1.3; L1 `11d33b167c3e`, separate native Linux `b068d04e3e74`, unchanged
million-instruction limit. No original load loop or whole-image run was launched.
[Key CSV](REQUIRED-MEMORY-STORES-20261013.csv) cites members of compressed raw
`results/v-required-memory-stores-20261013/raw.tar.gz`; saved causes come from
WK `212637`. WK's containing run supplies original admission and closure gains.
