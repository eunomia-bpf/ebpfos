# Ops-table package generator, 2026-10-01

- BTF/plan stage works: `generate.py` resolves lane P's exact table slots against the pinned kernel's ops-table BTF and published route methods. It writes a JSON package plan and route method mask.
- Raw evidence: `results/package-generator-20261001/dummy-plan/` and `eventfd-plan/`. Dummy resolves six post-init methods to mask `0x7e`; eventfd resolves five route methods to `0xba`.
- Next: emit call-frame wrappers and ELF/admission records from this plan, integrate the batch runner, then run all fixtures on KVM. No execution claim yet.
