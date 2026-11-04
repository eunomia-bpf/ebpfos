# Prepared-object and verdict-cache readback

All **781** prepared root ELFs match their recorded object hashes and object-specific verdict protocols. The check recomputed each protocol from the actual loaded ELF's BTF names and retained field-authority table, then recomputed the key with the recorded image, BTF and loader identities. It covers **256 reused receipts and 525 fresh loads**, without compiler or KVM calls. The parent has five fresh KVM batch archives; its named-body audit independently replays all 781 terminal triplets.

[Every checked object](object-audit.csv) is extracted from `results/wk-busybox-open-scope-20261014T093522Z/physical-object-audit.json.gz`, using the retained `verdict-cache-inputs.json.gz`, `field-authority.tsv.gz` and generated `load-objects/<id>.o.gz`. The complete root counts and cause/owner breakdown are in [the result analysis](analysis.md). `up_read` and `up_write` compiled but did not produce loadable objects: both stop because native `rwsem_wake`'s source ABI differs from the matching-image FUNC_PROTO. They receive no own-body admission or closure credit.

This host readback verifies cache inputs; it supplies no new admission, entry-execution or replacement-workload result. Generated objects retire only after the result evidence is pushed; the compressed readback and CSV remain.
