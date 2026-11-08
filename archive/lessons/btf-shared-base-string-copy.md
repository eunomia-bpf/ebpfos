# A split-BTF copy borrowed a string invalidated by its destination

The [RT component-table execution report and CSVs](../archive/experiments/rt-linking/component-tables-execution-20261028/analysis.md)
retain a real module-build resolver SIGSEGV. Source and destination split BTF
shared the same raw base. `btf_rewrite_str` borrowed a name from that base;
`btf__add_str` built its string index and freed the borrowed storage before
copying the name. The backtrace reached strlen through strset_str_append.

Copy the name before modifying the destination, then free that temporary copy.
This generic libbpf repair adds nothing to kernel execution. The real API
reproducer changes from signal 11 to success. An ordinary whole-image BTF copy
preserves all 61,345 types and 22,255 functions and is byte-identical before and
after. The module then builds against a matching private SDK and executes in KVM.
These are metadata and fixture results, not new Linux-function admissions.

The temporary allocation costs only cold metadata work. Independent source and
destination handles do not imply independent storage when both use one base.
Check borrowed-name lifetime before attributing a resolver crash to the encoder.
