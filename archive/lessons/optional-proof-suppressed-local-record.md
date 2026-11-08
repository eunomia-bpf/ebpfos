# A refused optional proof suppressed another supported rule

The callback pass selected literal-only partial evaluation before inspecting
a supplied local callback record. Refusal then marked the helper attempted,
so ordinary inlining of that proved record never ran.

[The sorting-path comparison and CSV](../archive/experiments/sc-static-calls/LOCAL-RECORD-FALLBACK-20261013.md)
reproduce the failure in the baseline host control. Keeping the independent
record candidate as a fallback removes the hub edge in 22 actual callers;
both arms compile 20, with the same two residual failures. Eight new refusal/
positive controls pass. This changes optional rule selection, not callback
typing, memory permission, source loop completion or verifier limits.
