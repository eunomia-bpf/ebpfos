# Private BPF stacks depended on the real entry's recursion guard

The [private-stack entry prototype](../../experiments/proto/private-stack-entry/README.md)
measured task-to-hardirq nesting in KVM on 2026-10-10. Its stock-admitted raw
tracepoint function used 99 instructions, 433 JIT bytes and a 128-byte frame:
64 bytes of source array plus compiler spills. Exact JIT text selects a
per-program, per-CPU frame through `r9` plus GS, without a new frame allocation
for each invocation. The scalar entry-kind spill is stored at `r9-80`.

The same program attached to task and timer tracepoints preserved all outer
values but delivered only 17 of 2,176 timer attempts: the program's stock
`recursion_misses` counter rose by 2,159. Distinct instances delivered all
2,058 timer attempts with no value errors or misses. Interrupted instruction
pointers at loop offsets `0x98`/`0x9b` witnessed 2,121/2,026 real timer interruptions during task execution, respectively. These counts are narrower than all recorded text hits.

An intentionally incorrect native caller ran the admitted same program
without the raw-tracepoint guard. It recorded 100,000 task and 2,119 timer
attempts independently of BPF storage. The component reported 97,885 task
and 4,234 timer calls, with 2,115 value errors in the timer bucket. Inference,
supported by the spilled kind and the counts: nested private-frame aliasing
misclassified outer calls as timer calls. A passing task-error counter alone
would miss this failure. The original accounting assumption failed in run
`-03`; corrected attribution and all raw evidence are retained in
`results/px3-private-stack-entry-20261010-04/`. No verifier, JIT or product
entry was changed, and the bypass is not a valid stock entry contract.

Stock `__bpf_trace_run` obtains the program's recursion context before calling
it and increments misses when already active on that CPU. That protects
storage but can suppress required work if adopted blindly as an OS entry.
Distinct instances cost additional code, maps and private storage; they are a
bounded control, not a compiler solution for all recursive call graphs. Normal
call-stack storage has different capacity/cost constraints, as the
[prior hard-entry control](stack-barrier-nested-entry.md) records. Entry and
storage choices must preserve required source work under
[Design P3/P4/P7 and Execution](../design.md).

NMI nesting, cross-CPU concurrency and arbitrary source callbacks remain
unmeasured. This is an entry-ABI fact, not a stock-verifier defect or a proof
for all private-stack program types. The native reference preserved values
through 2,111 measured live-loop interruptions in a separate guest.
