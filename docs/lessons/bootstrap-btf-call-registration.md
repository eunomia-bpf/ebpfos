# Parsed BTF does not make a kernel call available

The [early BTF prototype](../../experiments/proto/bootstrap-btf-kfunc/README.md)
parsed the native test kernel's 2,418,571-byte BTF before workqueue
initialization. Both RCU function IDs had already been resolved at image link
time. A two-instruction constant component admitted and executed at all seven
boot observations, so the allocator, verifier and JIT could perform this small
load throughout the test.

Nevertheless, the four-instruction balanced RCU component rejected with
`-EACCES` and `calling kernel function bpf_rcu_read_lock is not allowed` at
each of the five points preceding the stock common-call registration. The
same bytecode and BTF IDs admitted immediately after that registration inside
`kfunc_init`, and its 37-byte JIT returned 74565. The later observation agreed.

Availability and ownership remain separate requirements. After registration,
the unowned unlock rejected with `unmatched rcu read unlock`, and the unfinished
scope rejected at `BPF_EXIT`, both with `-EINVAL`. Registration did not bypass
the verifier's RCU state checks.

Bootstrap planning must include allowed-call registration, not merely BTF
parsing and symbol binding. The observed late initcall position is an existing
Linux initialization order, not a proof that registration inherently requires
all preceding boot services. This control did not move registration earlier
or measure the prerequisites of pointer-taking or sleepable calls. The native
RCU witnesses are not single-instruction KOperations or an end-state runtime.

One four-vCPU KVM boot produced 28 admission observations and nine admitted
executions. The print-only verifier diagnostic observer changed no admission
rule, analysis or budget. Exact source/compiler identity, overlay and compressed
serial evidence are in
`results/px3-bootstrap-btf-kfunc-20261010-02/`.
