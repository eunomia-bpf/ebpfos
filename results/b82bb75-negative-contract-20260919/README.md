# b82bb75 negative-section contract: raw evidence

Captured 2026-09-19 ~15:21 UTC from the retained primary workspace, at
`HEAD = c4a3822`. See
`/workspaces/.agent-state/ebpfos-supervisor/busybox-24h-20260918/b82bb75-contract-20260919.md`
for the argument; this directory is the raw material.

## Files

* `reject_stack_pointer_identity.inlined.ll` — the exact text the failing
  assertion `test_pointer_provenance.py:6029` sees, captured by intercepting the
  single failing `assertRegex` call. `re.compile(r"call .*@pointer_bucket")`
  does not match it; the very next line,
  `assertNotIn("ebpfos.identity", ...)`, passes on it.
* `transformed.full.ll` — the whole transformed module from the same run
  (128,494 chars), so the inlining selectivity can be checked across callers
  rather than inferred from one body.
* `minimal_repro.ll` — an eight-function clang fixture retracing the trigger
  shape (`pointer_bucket` called with both `&local` and a real object pointer).
  It is **not** sufficient on its own: the provenance pass aborts on it with
  `eBPFOS projected provenance relation must be unique`, because it lacks the
  relation machinery the real fixture supplies. It is kept as the shape
  reference, not as a runnable gate.

## Reproduction

```
python3 -m unittest tests.target-upstream-jit-request.test_pointer_provenance.PointerProvenanceTest.test_exact_pointer_provenance_sidecar
```

## Measured facts

```
pointer_bucket definitions in transformed.full.ll: 0
consume_inode                   (non-stack) : calls @pointer_bucket = no, ebpfos.identity = yes
reject_stack_pointer_identity   (stack)     : calls @pointer_bucket = no, ebpfos.identity = no
```

The discriminator still discriminates: the stack-derived pointer is not minted
an identity, the non-stack one is. The broken assertion is the *shape* one.
