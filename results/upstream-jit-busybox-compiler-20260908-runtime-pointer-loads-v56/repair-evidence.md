# Runtime pointer-load semantics

- Focused suite: 47 tests passed, 7.278 seconds.
- Regression against the preceding source loaded in memory: all four
  linked/relocated and ordinary/volatile cases fail with the old helper-call
  substitution; no test errors. All pass with real calls.
- Real request: 1,465 components, 146,699 instructions, 7,334 compiler calls.
- Two actual 23-instruction loader bodies retained, with 222 real incoming
  BPF PSEUDO_CALLs and zero projected incoming calls to those two functions.
- Removed frozen pointer records: 209 helper loads and eight direct slots;
  both corresponding v56 record arrays are empty.
- Real four-vCPU compiler KVM failed: R0 invalid mem access 'scalar' after
  12 instructions in pcpu_setup_first_chunk, reading offset 56 from the loaded
  allocation-info pointer. No artifact or workload completion.
- Trace target 142451 differs from request target 142455 due verifier fixups.
  The latter maps to pcpu_setup_first_chunk, component
  sha256:cdd1340c8e43c89b0331399f0264f683c258aaf05c1fa645707741c012d81f23.

This summarizes executed focused tests and request inspection; the accompanying
stdout/stderr, command and identity files retain raw KVM execution evidence.
Other projections remain; this does not establish full canonical admission.
