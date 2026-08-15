# Plan Review Round 1

Verdict: **BLOCKED**

The scientific direction and citation-only comparison against K42, Bento,
PROTEOS, and BPF Map Tracing are appropriate. No additional numerical baseline
is required for this binary feasibility experiment. Five defects must be fixed
before execution:

1. Four writers inherited one open file description, so regular-file
   `fdget_pos()`/`f_pos_lock` could serialize the entire provider invocation.
   Keep the parent's FD 3, but give the other writers stable independent OFDs
   opened before enrollment.
2. A stock BusyBox shell cannot report the raw return count and errno of the
   underlying `write(2)`, and a builtin may split or retry output. Use a tracer
   independent of the nucleus and invalidate any operation that is not exactly
   one observed scalar syscall.
3. Concurrent E3 fault semantics did not define admission fencing, in-flight
   drain, ordering of successful E3 deltas, the authoritative E4 reconstruction
   source, or retry behavior. Freeze all of those before implementation.
4. Frozen tmpfs-body counters do not prove that state or the complete provider
   has left Linux: BPF maps, VFS, memory management, and the nucleus remain
   Linux mechanisms, and a stale tmpfs recovery copy may remain. Limit the claim
   to authoritative scalar semantics/bytes in a verifier-accepted provider and
   zero reachability of the declared retired tmpfs bodies.
5. The exact commands are presently an execution agreement, not executable:
   the route, BusyBox image, controller, extractor, checkers, and environment
   plumbing do not yet exist. A second review may approve the revised design
   for implementation, but execution stays blocked until the commands pass
   syntax and CLI smoke checks.

Even a complete positive result is one strong real-Linux foundation, not the
whole paper. Exceeding the closest systems still requires a coupled component
graph, P6/open-composition evidence, and a machine-checked theorem.
