# Same-image BTF shape check for native handle imports (2026-10-02)

The planner compared every native `handle_call` import in the four local and
combined cuts with the consumer and provider LLVM signatures and the provider
FUNC prototype in the same build's `vmlinux` BTF. All 28 import sites match at
coarse ABI shape: 16 local and 12 combined sites, covering seven distinct
providers. No BTF FUNC was missing or ambiguous. The per-site evidence and BTF
IDs are in [`import-btf-checks.tsv`](../../../../archive/experiments/p-planner/import-btf-checks.tsv); the generated
contract carries the same evidence on each import.

This check compares integer width, floating-point width and opaque pointer
positions. It does not prove pointee compatibility, pointer provenance,
ownership, lifetime, valid calling context or kfunc admission. The cut,
crossing counts, coverage and external ops-slot BTF results are unchanged.
Raw compiler/probe/planner output: `results/p-import-btf-20261002/`. The
dynamic weights still come from E2's earlier KVM trace; this static audit did
not run a new guest.
