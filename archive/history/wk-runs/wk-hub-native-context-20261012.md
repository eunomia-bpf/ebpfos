# Repair the hub watcher's native guest handoff

Raw: `results/wk-hub-native-context-20261012/`. [CSV extract](wk-hub-native-context-20261012.csv).

After the eleven-import whole-image wave completed preparation, three scoped
checks stopped before compilation: revisions `d7e8fdc46`, `9a119e3b71` and
`a7ef75d145` requested the absent sibling
`source/tools/lib/bpf/libbpf.a`. The full controller had received an explicit
matching-library override when adopting this guest; the separate hub watcher
had not inherited it. Their already-pushed failure analyses remain failures,
and the board retains its last completed measurement. The full batch continues.

The scoped controller now selects the existing image's
`tools/bpf/resolve_btfids/libbpf/libbpf.a` when the default sibling archive is
absent. An explicitly supplied missing archive still fails. Actual library
hash `7adc6c16ff9f` is retained in the scoped preparation context and measured
identity. No library, canonical IR, BTF or image is copied or substituted.

The same handoff preserves the frozen native list, runs the existing NativeSet
pass before assembly preparation, and seeds native declarations as native rows.
Only actual compiler-marked import edges are terminal dependencies. Ordinary
edges still require real bodies; native bodies are neither compiled nor counted
as eBPF own-body admissions. The APIC board aliases resolve only when their real
prepared trampoline entries carry NativeSet metadata. Native rows explicitly
leave caller prototype verification pending.

Twenty-five host controls pass, including library selection, explicit missing
archive refusal, frozen-list retention, mixed native/ordinary edges and APIC
alias accounting. An independent readback of the actual prepared inventory
selects exactly the six native hub entries, with zero eBPF compilation or
admission claims. This repair starts no KVM run and establishes no admission,
closure or BusyBox gain. The pushed repair triggers another scoped watcher
check; its completed result will update the board separately.

Compressed source, controls, inventory readback and prior failure excerpts
remain until this analysis and CSV are pushed, then may retire. Active compiler,
cache and full-run inputs remain in place.
