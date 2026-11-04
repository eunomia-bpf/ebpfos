# Preserve failed launches through the shared KVM transport

Raw: `results/u-write-once-proof-20261018/contract-differential/`.

The first compiled fixture rejects both objects at load. Its launch script enables `set -e`; because that script runs inside PID 1, the second refusal exits init with status 4 and panics the guest before it exports either verifier log. Neither rejected program executes. This is a transport failure after an actual verifier refusal.

The shared `runtime/link/pipeline.py` now runs each launch in an unconditional child shell. PID 1 records the child status, preserves an existing inner failure, and exports the normal compressed outputs. The child is not placed in an OR condition, which would suppress its `set -e` behavior. `exit`, `exec` and shell options stay inside the child. The host still refuses a nonzero launch. No experiment-specific transport is added.

Six host controls pass. The next real native/compiled KVM pair retains both complete transcripts, both verifier logs (14,826 and 21,993 bytes), and compiled launch status 4; the shared command correctly reports a failed launch. The subsequent source-guard case also retains its distinct refusal. The final corrected compiler fixture completes in separate native and compiled boots, matching 2,048 records. Earlier failed variants receive no compiled-execution credit. [Every attempt](differential-attempts.csv). These are four separate KVM pairs, not repeated admissions of an original Linux function.

This is the minimal shared transport repair U needed while checking argument contracts. It adds no verifier rule, annotation, field fact, linked function or timing claim. The compiler mechanism and complete cause-group comparison are recorded separately in [the class analysis](analysis.md).
