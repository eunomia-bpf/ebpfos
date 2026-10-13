# Namespace-salted name hashing

Completed WK `084455Z` records canonical `kernfs_name_hash` as a processing-limit
blocker on 838 overlapping BusyBox paths, state `not_checked`.
[priority.csv](priority.csv) retains the exact ranking. Leading STATUS/previous
next-layer loop questions already have prototypes. Source inspection of
`strstr` repeats the already measured `strnstr` comparison-loop shape and is
not compiled or guest-executed again.

`results/proto-string-substring-20261013-preflight/` retains that source-only
inspection; `results/proto-kernfs-name-hash-20261013-preflight/` retains one
recursive hash/length extraction from canonical LLVM 18.1.3 IR. Neither gives
an admission/execution result. [selection.csv](selection.csv) records both.
`results/proto-kernfs-name-hash-20261013-01/` retains frozen sources, derived
IR/objects, native disassembly, verifier logs and separate four-vCPU, 1-GiB
native and compiled KVM output. First builds and both guests pass.

The private baseline reproduces -E2BIG at 1,000,001 processed instructions.
The unchanged two-edge cut admits at 342 processed instructions; sixteen
ordinary calls admit at 405, with the same 176-byte saved record and unchanged
1,000,000-instruction limit. No source length bound or result cap is introduced.

All 950 original calls match an affine arithmetic model and observed clone.
All 1,900 compiled comparisons preserve exact results, full input bytes and
634,558 ordered reads, zero errors. Each form records 643 namespace reads,
158,793 length bytes and 157,843 hash bytes. Within each call, any namespace
read precedes the length scan. The terminating NUL belongs only
to the length pass. Trace-derived length/hash backedge counts
157,843/156,940 exactly match single-step pending phases; sixteen calls reduce
external pending returns from 314,783 to 19,362. Every pending trace is a
native prefix; all done/invalid entries are unchanged.

Eighteen inverse-selected salts cover all reserved outputs (2, 3, INT_MAX-1),
six cases alias names with namespace ID bytes, and every nonzero byte is tested
with NULL and a high namespace ID. The [README](README.md) gives U exact cuts,
source widths, namespace-read ordering and all saved cells. Live kernfs object
bounds/lifetimes, typed saved pointers and compiled re-entry remain open.
There is no product edit, full run, native registration, KOperation or WK gain.

Actual image is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
LLVM 18.1.3/BPF v3; its context differs from WK's L1 image. Actual guest logs
contain no BUG, WARNING, Oops or panic. Raw remains compressed and untracked;
small results and source-cell mapping are committed as CSVs, each below 1 MB.
