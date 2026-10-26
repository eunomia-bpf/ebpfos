The argument-scope tool generates experimental A/B contracts from kernel BTF,
source debug types and mandatory source accesses. It is outside the default
compiler pipeline. A uses an untrusted nominal object argument; B uses a
trusted argument only for an inferred interface with a mandatory source
access. Explicit source contracts and NULL-sensitive paths remain intact.
The ordinary verifier still has to accept every access, call and store.

Build and check it on node disk:

```sh
sh tools/componentizer/scope/build.sh /var/tmp/ebpfos-p/scope-arguments
python3 tools/componentizer/scope/test_arguments.py \
  --tool /var/tmp/ebpfos-p/scope-arguments \
  --btf .build/wk-link-image/image/vmlinux
```

The executable reads `IMAGE_BTF MANIFEST.tsv inventory|A|B OUTPUT_DIRECTORY`.
Each manifest row contains an ID, function symbol and plain or gzip LLVM
bitcode path, separated by tabs. JSON lines report all inputs, including
unsupported signatures. Changed variants go to the output directory; their
LLVM instructions are unchanged. `ebpfos.verifier.scope` records the applied
argument options and preserves earlier options. This metadata is candidate
preparation, not a complete function tier or an admission verdict.

`tools/eval/whole_image/scope_arguments.py` runs all compiled original functions
and writes small CSV parts. Its config names the exact source census, BTF,
executable and worker count. Candidate counts cannot rank admission gains.
`scope_baseline.py` can replay the exact retained source inputs through the
snapshot compiler with the existing direct-mode recipe, then use the shared
whole-image linker and KVM loader. The experiment's current state and the
single-census handoff are in
[the analysis](../../../experiments/p-verifier-scope-20261026/analysis.md).
Repository execution and coordination rules are in [AGENTS.md](../../../AGENTS.md).
