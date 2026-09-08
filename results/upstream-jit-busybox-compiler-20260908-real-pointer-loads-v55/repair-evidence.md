# Actual pointer-load preservation

The production packer no longer replaces a loaded pointee with the address of
its containing object. This is a semantic correction, not successful admission.

- Focused unittest discovery: 46 tests passed (6.886 seconds).
- New packer regression against previous HEAD source, loaded in memory: one
  expected assertion failure, zero errors. It passes with the corrected source.
- v54-to-v55 byte comparison: all 3,192 previously substituted pointer loads
  match their original bytes. New pointer-load relocation records: zero.
  Dependent traversal projections: 52 previously, zero now.
- Regenerated request: 1,463 components, 146,649 instructions, 7,536 compiler calls.
- Real four-vCPU KVM: FAILED; raw stdout, stderr, command and identities retained.
  No compiler artifact. alloc_fs_context credential load at 115203 yields scalar;
  write at 115206 rejects with R9 invalid mem access 'scalar'. Processed 483
  instructions. The QEMU process exit zero does not override guest failure.

The focused checks and byte comparison were executed before writing this record;
this file summarizes those observations and is not itself test output. Other
projection families and KOperation placeholders remain; no claim of BusyBox
continuity, canonical closure admission or zero-donor execution is made.
