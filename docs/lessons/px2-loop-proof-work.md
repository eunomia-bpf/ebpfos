# Static loop size is not verifier proof cost

Stock KVM rejected 10–15-instruction unconstrained-count, recurrence and indexed
walk fixtures after 1,000,001 processed instructions; fixed/clamped counts,
right shifts and bounded retries loaded. Evidence:
`results/proto-loop-shapes-20261010/` shape archive and state statistics.
The corresponding bounded-step control saved and resumed 4,096 iterations with
matching native results; syscall-triggered costs do not establish the eventual
runtime's direct re-entry cost or preservation of kernel execution context.
