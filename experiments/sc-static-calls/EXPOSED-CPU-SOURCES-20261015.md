# Exposed per-CPU source objects

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Retain the source template under the existing exact current-CPU selector after symbol exposure | 35 integer-address origin bodies; one store/one writer repaired | 0 established; WK pending | 22 host controls; old compiler fails; full object suite passes; no KVM differential |
| Complete current writer/indirect-root comparison | 463 functions /3,412 stores | 0 established | Unknown stores 552→551; every source operand unchanged |

`account_process_tick` loses its last unresolved ordinary store; it already
compiled in WK's checkpoint. One pointer load recovers its actual source type;
all other pointer queries and every call-field set agree. Callback overlaps,
erased initializers, wrong layouts, missing source bindings and invalid extents
retain their obligations. Remote CPU offsets and decoded page addresses stay open.

Priority from WK `003254` and M2's reachability tool: writer closure blocks
81 indirect roots, reaching 1,529 CORE /14,765 image /841 BusyBox functions.
The leading ops field is `tracepoint_func.func` (310 readers; 1,573 /14,834 /829);
the leading static binding is `tp_func_kmalloc` (1,526 /14,770 /829).
Counts overlap and measure source reach, not admissions. [Complete ranks,
every paired store/query and controls](EXPOSED-CPU-SOURCES-20261015.csv).

LLVM18.1.3; compiler base `93ddf4f88`; borrowed prepared IR `13a742eafa9b`,
matching descriptor `97a92b81cc8b`; no input copied. Compressed raw:
`results/sc-integer-origins-20261015/evidence.tar.gz`. Initial fixture-builder
failure and unavailable ASan runtime are retained separately from passing checks.
WK's latest checkpoint is807/1,012 compiled (+103/0 losses), with admission and
closure pending; the preceding completed scope remains91 admitted /78 closed.
