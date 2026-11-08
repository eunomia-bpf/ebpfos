# Candidate fields do not grant write authority

The C++ cut authority generator previously copied M3
`single_source_candidate` field rows into the loader's numeric declaration
files. M3's ownership table explicitly says those rows are candidate evidence,
not write grants. This change keeps them in the review TSV, labels each row
with its ownership status and emits a numeric declaration only for an explicit
`owned` row whose source, type version and matching image BTF field agree.

On the current exact-image 13-object cut, the before and after C++ builds both
produced **48** candidate review rows. The number of programs with loadable
field declarations changed **22 → 0** because all 48 rows are
`single_source_candidate`. A one-row `uprobe_task.signal_denied` fixture checks
both sides: the candidate remains review-only; changing its status to `owned`
produces one declaration for the same BTF field. The fixture tests generation,
not ownership of that field.

Raw outputs are in `results/u-field-owned-20261005/` (`candidates-before.tsv`,
`candidates-after.tsv`, `load-before/`, `load-after/`). The test is
`test_field_authority.py`. The latest four-vCPU KVM admission result remains
**13/1,031 compiled, 6 stock-verifier admitted, composed unmeasured**;
this change does not alter that run because its canonical configuration did
not pass an M3 ownership table to the loader. The candidate rows cannot
authorize the four observed read-only field failures. An established owner
declaration is needed before those writes can be retried.
