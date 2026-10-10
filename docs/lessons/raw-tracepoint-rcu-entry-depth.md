# A raw-tracepoint wrapper adds its own RCU scope

The native caller's RCU nesting count was not the compiled callee's entry
count in the
[interrupt pointer prototype](../../experiments/proto/interrupt-rcu-pointers/README.md).
The first runtime oracle assumed equality. All 12,288 compiled calls arrived,
but every one of the 24 context/level/program cells reported a depth error:
the compiled entry count was exactly one greater than the native count.
This failing oracle is retained in
`results/px3-interrupt-rcu-pointers-20261010-02/`.

`__bpf_trace_run` wraps the program in `rcu_read_lock_dont_migrate` and
`rcu_read_unlock_migrate`, in addition to its recursion guard. Native task
levels 1/2/3 therefore become compiled levels 2/3/4, and hard-interrupt levels
0/1/2 become compiled levels 1/2/3. A compiled local RCU scope adds another
level and restores its entry level; the wrapper restores the native caller's
level before returning.

The corrected oracle separately records value, storage and depth errors.
All 12,288 calls pass in
`results/px3-interrupt-rcu-pointers-20261010-03/`, with zero recursion misses
and no native IRQ, preemption or RCU-state changes. The same admitted
programs run in both contexts through the actual stock entry wrapper.

Describe and measure the whole entry path when assigning a context contract.
A counter sampled immediately before a wrapper call is not necessarily the
counter visible inside compiled code. This adds no verifier rule and does
not establish the contracts of other entry mechanisms or NMI.
