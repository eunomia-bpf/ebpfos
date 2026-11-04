# Measured parameter-name comparison

Compressed `results/proto-parameq-20261013-01/` retains the selected source,
unchanged generic split, generated native/BPF objects, complete named verifier
logs and two separate KVM command/serial streams. The adjacent preflight raw
retains the one-function recursive canonical extraction. Canonical IR, BTF
and the image stay in place. First builds and both guests complete with zero
controller errors and no kernel warnings. LLVM 18.1.3/BPF v3 and the actual
diagnostic image are identified in the README; WK's L1 image differs.

The native guest runs original `parameq` plus an observation clone on 90
unchanged field images. Both match a separate dash/underscore model and
complete read-order reconstruction. The compiled guest checks both admitted
forms against every native prefix and final read sequence, all input bytes
and the Boolean result. All 180 comparisons preserve 258,014 reads, zero
errors. There is no observation-induced mutation: the two string buffers
remain immutable throughout each source call.

The independent model separates a full left length scan from comparison
pairs through the first mismatch or equal NUL. Its trace supplies exact
source-edge counts: length has one continuation per nonzero byte; comparison
has one per equal pair after its initial forward pair. Native-derived totals
52,057/38,297 match the single-step phases. Sixteen-call pending totals equal
the quotient of each request's taken edges by sixteen, with source completion
handling the remainder. [boundaries.csv](boundaries.csv) records exact labels.

The uncut load returns `-E2BIG`, with the raw processing-limit failure at
1,000,001 instructions. The first extract assumes -22, so it fails after
both successful guests. `initial-extraction.py.gz` and
`initial-extraction.json.gz` retain that reporting error; checking the actual
-7 alongside its raw cause repairs extraction without changing objects or
repeating execution. [attempts.csv](attempts.csv) keeps that distinction.
The existing [wrong-errno lesson](../../../../../archive/lessons/negative-verifier-test-wrong-errno.md)
records the recurrence.

Primitive and group receive independent named successes at 237/300 processed
instructions, with 161/224 BPF slots and 831/1,116 JIT bytes. The existing
full-width record needs 152 bytes and thirteen spills; it is not refined.
No loop cap changes completion, and no new low-level operation is built.

This is a compiler control-flow result for the original scalar/string logic.
Private encoded addresses and checked byte readers leave live source-pointer
authority, object lifetime and compiled runtime re-entry open. No product
change, native-set addition, full-run count or BusyBox execution is claimed.
