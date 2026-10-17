# Serial searches keep the original exclusion rule

`results/proto-ftrace-reference-20261013-03/` retains compressed frozen sources,
the unchanged shared cut, two-function extraction, derived objects, commands
and separate native/eBPF KVM reports. Both four-vCPU, 1-GiB guests finish with
zero status. All 1,767 original and observed native calls match an independent
filter result model. All 3,534 compiled comparisons preserve **359,872 ordered
reads**, results and source bytes. Pending prefixes match native; done and
invalid-phase calls leave all storage unchanged. [Measurements](measurements.csv),
[native histories](native-edges.csv).

WK `084455Z` records the compiled loop-bound body on 838 overlapping BusyBox
paths. Its containing function is unmeasured by the earlier single-hash lookup
prototype. The private unsplit form rejects at instruction 166 after 188
processed instructions and seventeen states. Step/group admit after 435/494
instructions and 35/44 states, with independent named global checks including
the step, grouped wrapper and checked reader. The limit remains 1,000,000.
Their 303/366 BPF slots produce 1,544/1,829 JIT bytes. Both retain sixteen
conservative full-width spills in 176 bytes; the 71,248-byte map also includes
private tables and histories. No encoding or timing improvement is inferred.
[Priority](priority.csv).

The README names both exact mismatch edges, cursor PHIs and saved cells.
The pending cursor points to the current entry's next-link field; the next
pointer is read on re-entry. Successful matches skip that link. An independent
history parser checks the original NULL/count/modified-bit classification,
including the repeated positive empty test after trace-all fails. It recovers
50,640 positive and 33,030 exclusion backedges and reproduces one-call and
grouped phase counts. A group can finish positive membership and enter the
exclusion loop within the same entry. [Boundaries](boundaries.csv).

Of the 1,767 plans, 731 disabled ops stop after the flags read; 66 trace-all
cases return true. All 304 positive misses skip the exclusion search; 498
exclusion hits return false, and 168 allowed cases return true. Both walks
execute in 663 plans. Shared-hash, NULL-hash, modified-zero-count and inconsistent
count cases retain the exact source classification. Three duplicate-key cases
stop at the first positive and exclusion hits, using fourteen reads each.
Chains through 257 entries cross both returning boundaries; the longest
single-call execution returns pending 513 times. These finite cases do not
prove live RCU topology or concurrent hash stability. [Coverage](coverage.csv).

`results/proto-ftrace-reference-20261013-01/` fails the host controller build:
its local oracle vector shadows the expected-result function. Attempt `-02/`
repairs that name but fails linking because the one out-of-line source callee
was omitted from the scoped extraction. Neither attempt runs a guest. The
successful scope includes the original `ftrace_lookup_ip`; native retains its
call and the split form inlines its actual body. Source layout checks validate
ops 200 bytes (flags 16, hash pair 80), pair 40 bytes (exclusion 0, positive 8),
hash 48, entry 32 and node 16. [Attempts](attempts.csv).

LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
diagnostic image, distinct from WK's L1 context. Verifier/JIT semantics and
budgets remain unchanged. Both source bodies are pure C; unrelated module
assembly is removed during scoped reduction. Live RCU authority/lifetime,
concurrent publication and compiled re-entry remain open. There is no product
change, new native-set entry or KOperation, full batch, or original WK gain.
