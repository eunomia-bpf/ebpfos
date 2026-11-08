# Matching-image BusyBox unmapped x86 forms

The adjacent TSV ranks **all 187 distinct unmapped forms** in the same-image
LTO direct-call closures of **1,021 executed functions**. **901** closures
contain at least one unmapped form; **898** have `unmapped_x86_operation` as
their first compiler failure. `affected_executed` counts functions blocked by
that form alone or alongside others; `sole_form_executed` counts closures
where it is the only distinct unmapped form. Counts overlap across forms.

The form key contains kind, assembly/intrinsic, constraints, signature, side
effect and call kind, with text fields base64 encoded. Sorting is by affected
functions, then sole-form functions, then exact key. The first five forms
affect **806, 805, 795, 795, and 786** functions; all have zero sole-form
closures. The leading sole-form opportunity is `movq %gs:$1, $0` with **3**
sole-form closures and **778** affected functions. Direct calls outside this
LTO unit and indirect calls are excluded.

Source: `results/m3-busybox-abi-20261002/frontier/` and the real four-vCPU
trace on image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
These are preflight counts, not verifier admissions or execution outcomes.
