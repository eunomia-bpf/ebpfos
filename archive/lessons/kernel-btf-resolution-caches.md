# Kernel BTF has no user-BTF resolution caches

The first X2 field-range consumer used `btf_type_id_size()` recursively on
native object members. The existing type-authority KVM regression reached a
qualified member of `task_struct` and faulted in `btf_resolved_type_id()`:
the native BTF had no `resolved_ids` array. A successful allocated-object test
had not exercised this representation.

Use `btf_type_skip_modifiers()` followed by `btf_resolve_size()` when walking
both program and native BTF. These inspect the actual declarations without
requiring the caches produced by user-BTF validation. The range rule still
checks the actual object's layout before transporting a program tag.

The failed guest is retained under
`results/u-x2-fields/kvm-consumer/type-authority`; the repaired allocated,
native-object and authority guests are recorded in
[the workstream CSV](../../experiments/u-verifier/runs.csv). No faulty kernel was
published. This fixes a link-time verifier crash; it adds no call-path check.
