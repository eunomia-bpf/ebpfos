# component-gen

`component_gen.py` is a fail-closed front-end to the ordinary C-to-LLVM-BPF
path. It validates a component contract against an externally pinned policy,
builds the real provider sources, audits the final ELF/BTF, and atomically emits
two BPF objects plus a deterministic C header, manifest, and loader-check JSON.
It does not replace LLVM's BPF backend or accept raw native code.

The result is a host admission package. It deliberately records
`runtime_enrollment_complete: false`; kernel enrollment must still rehash,
verify, and bind the admitted ELF/program identity before this becomes a
runtime security boundary.

For the fault-test runtime policy, `package` also emits a deterministic
`split-v1-to-v2` state-adapter record and domain-separated detached-signature
request. The record is compiler/package evidence only; the kernel checkpoint
ABI does not consume it yet.

From the repository root, using the trust anchor pinned by this test fixture:

```sh
policy_hash=sha256:3f047e7e85cc06472131e554b46f02d43051add13212b3c66a316ece122b2984
python3 tools/component-gen/component_gen.py validate \
  contracts/file-provider.json \
  --policy contracts/policy/file-provider-admission.json \
  --expected-policy-hash "$policy_hash" \
  --source-root .
python3 tools/component-gen/component_gen.py generate \
  contracts/file-provider.json \
  --policy contracts/policy/file-provider-admission.json \
  --expected-policy-hash "$policy_hash" \
  --source-root . \
  --output-dir /tmp/ebpfos-contract
```

`--policy`, `--expected-policy-hash`, `--source-root`, and `--output-dir` are
mandatory for generation. The output directory must not exist and its parent
must already exist. No files are published on admission failure.

Run the complete deterministic, schema, real-ELF, and negative-mutant gate:

```sh
tests/component-gen/check.sh
```

See [`docs/component-compiler.md`](../../docs/component-compiler.md) for the
trust model and exact admission checks.
