# X4: keep liveness bitmaps off the native stack

Question: can the verifier record and inspect large liveness masks without
mask-sized native C stack temporaries, while preserving its decisions?

Setup: the existing upstream liveness walk already stores suspended frames
on the heap (TIER e018c0a2e), and its joins already update words in place.
This change completes that storage rule for every bitmap helper, range
accumulation and log formatter. It has no function-name cases, compiler
annotation requirement, new verifier policy, budget increase or runtime
instruction. Full reads use one immutable mask; bounded reads and complete
writes accumulate into their existing heap records.

[Configuration](config.json) records the exact retained source base, changed
liveness file, kernel commit, compiler, image digest and guest version. The
candidate is Linux 7.1.8 built with Clang/LLD 18 and full LTO, using
BPF_STACK_SHIFT=13 and the existing single build directory. It is not a build
of the moving shared kernel HEAD. Real KVM uses a small guest and the actual
normal BPF verifier and JIT. Hand-built programs exercise local calls and
ancestor stack accesses; they are focused fixtures, not a source census.

| Check | Result |
|---|---|
| Actual bitmap helpers and access recording against an independent byte-range oracle | Pass, including aliasing, conservative reads, partial writes and allocation errors |
| Clang native-frame warning as an error | Candidate passes; the extracted pre-change access recorder fails the same diagnostic guard |
| Maximum supported local-call depth, logging disabled and enabled | Verified tier and expected execution result |
| High stack slot and aligned half-word reads across a bitmap word | Verified tier and expected execution result |
| Reused callee with distinct ancestor pointers | Verified tier and expected combined execution result |
| Bounded variable ancestor offset | Verified tier and expected results for each input |
| Constant and variable out-of-bounds ancestor reads | Rejected for stack bounds; never executed |
| Complete `make test` | Pass |

[Results](results.csv) retain per-case verifier verdicts, execution results
and timings. Raw candidate console output, verifier logs, loader build
command and guest command are under
`results/verify3-stack-exhaustion/final-kvm/`. Unit and complete test output
are alongside them. Failed setup attempts are retained: the first fixture
used a misaligned read, and the next used prohibited stack-pointer
subtraction. The final fixtures use aligned reads and bounded addition.
An earlier retained-source compile exposed unmigrated by-value callers;
it failed before execution. An interrupted baseline rebuild and full test
have no successful exit record and are not included as passing evidence.
A later full test attempt passed runtime checks but hit a shared libbpf
compile failure: its cached exported UAPI lacked BPF_BTF_SOURCE. The
header was regenerated under the cache lock, without changing another
workstream's source, and the complete suite was rerun. The failed output remains
under the same raw directory.
The next attempt hit an assembly test's stale expectation that an earlier
pass must reject undefined multiply flags. Its owning workstream updated the test
to require retained assembly for the backend. The focused retry passed, and
the full suite was repeated. VERIFY3 changed no assembly source.

The storage argument is local: replacing copied operands with references
leaves each word equation unchanged. Accumulating a range directly in its
destination is the same union as accumulating into a zero mask and then
merging it. References are consumed synchronously while the existing frame
records remain allocated through the caller merge. Complete-write rounding,
out-of-bounds handling, conservative
full reads and allocation-error propagation remain unchanged. Every
consumer uses the same generic representation.

Limits: KVM establishes these focused execution and rejection cases, not a
whole-image safety or progress proof. The larger synthetic host bitmap tests
arithmetic and native-frame behavior only; it does not enable a larger guest
stack. The compiler frame diagnostic uses extracted code and no inlining;
it is not a production frame bound. The earlier recursion crash was already
fixed; this item does not claim to reproduce or fix it again. The retained
setup image is diagnostic only; no matched admission comparison is claimed.
This workstream ran no whole-image measurement and reports no coverage change.
MEASURE owns that result.

Conclusion: the remaining mask-sized liveness copies are removed through
one generic storage rule. Focused unit and real KVM tests pass, including
bounds rejection. The verifier retains its checks and the existing tier rules.
