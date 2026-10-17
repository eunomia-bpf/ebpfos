# Glob token, star and class loops

Completed WK `084455Z` records canonical `glob_match_str` as a verifier-limit
blocker on 838 overlapping BusyBox paths, with state `not_checked`.
[priority.csv](priority.csv) retains that distinction. Existing READMEs
already measure STATUS's leading BusyBox loop blockers and earlier next layer.

`results/proto-glob-match-20261013-preflight/` contains one recursive source
extraction from canonical LLVM 18.1.3 IR, with no guest or admission claim.
`results/proto-glob-match-20261013-01/` contains frozen C++/test sources,
derived IR/objects, native disassembly, verifier logs and separate native and
compiled KVM output. First builds and both four-vCPU, 1-GiB guests pass.

The private uncut entry reproduces the jump-limit failure: -E2BIG at 8,193
jumps, 221,196 processed instructions. The unchanged generic three-edge cut
admits at 737 processed instructions; sixteen ordinary calls admit at 857.
The record is 784 bytes, with no carried-state encoding change. The verifier's
1,000,000-instruction limit and analyses stay unchanged.

All 2,394 original native calls match explicit expected answers and the
observation clone. The fixtures include all 64 Linux glob KUnit cases in
both modes, unsigned-byte classes/escaped literals, repeated stars, failed
suffix retries, long classes, malformed classes and bounded/embedded-NUL text.
All 4,788 separate-native/JIT comparisons preserve exact Boolean results,
input bytes and 168,654 reads, zero errors. Every pending trace matches a
native prefix. All three phases return/resume in both compiled forms.

Native taken-edge counters 28,806/2,864/7,314 exactly match single-step pending
counts. Sixteen calls reduce external pending returns from 38,984 to 2,304.
Each form reproduces 50,923 pattern and 33,404 text reads; no observed pattern
read passes its terminator or bounded text read reaches its end pointer.
The external fixture guard and trace buffer do not stop any case. These finite
checks do not prove arbitrary patterns or a complete live caller contract.

The [README](README.md) gives U exact cuts and resumption: preserve the last
star's retry pair at the outer latch, the hoisted text-end predicate in the
star loop, and accumulated match/cursor/already-loaded byte in the class loop.
[saved-values.csv](saved-values.csv) records all 92 full-width spills and
[source-values.csv](source-values.csv) connects them to actual pre-cut IR.
No semantic matcher is substituted and no numeric source bound is chosen.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
LLVM 18.1.3/BPF v3. This existing diagnostic image differs from WK's L1 image.
Guest kernel logs contain no BUG, WARNING, Oops or panic. Live bounds/lifetime,
typed pointer storage and compiled runtime re-entry remain open. No product
edit, full run, native registration, new KOperation or WK gain is claimed.
Raw remains compressed and untracked; all small CSVs are below 1 MB.
