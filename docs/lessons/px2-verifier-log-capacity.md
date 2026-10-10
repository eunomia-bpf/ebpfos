# Verbose verifier logs can fail a valid timing load

The 4,096-call `hex_to_bin` timing entry printed its global-function success and
40,990 processed instructions, but an 8 MB level-2 log filled and the load
returned `ENOSPC`. Level 1 admitted the same entry without changing verifier
limits. Raw: `results/proto-code-quality-20261010/failed-verbose-log/` and `kvm/`.
Trade-off: level 2 preserves every earlier function check, but instruction and
precision traces can exceed a small buffer. For this one-function performance
control level 1 retains the named success; it is not a substitute for WK's
per-function attribution. Admission still requires the actual syscall result.
