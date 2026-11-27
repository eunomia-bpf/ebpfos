# Twelfth version: express existing parser exhaustion tests as ranges

R11's first report1978 still refuses both I/O roots. Receive's terminal
numeric-loop trace now includes input-buffer base9248 and cursor values
reaching map end22640;the initialized peek window is not a complete fix for
the remaining parsing path. Send still stops at the optional-minus read in
reply framing. Complete separate ordinary summaries and incomplete verbose
tails remain in sites-1978;no program was published or executed.

The shared parser maintains0<=cursor<=n on every actual path:initial cursors
are0 or1 after the existing nonempty test;single-byte increments follow the
existing exhaustion test;bulk advances follow the existing size+2<=n-at
test;number termination reserves two bytes for CRLF. R12 expresses the same
six existing exhaustion sites with cursor>=n instead of cursor==n,and the
same two-byte-shortage test with n-cursor<2 instead of cursor+1==n.
Short-circuit evaluation protects the subtraction. There is no additional
guard site,loop bound,branch,caller premise,helper contract or verifier
setting. On reachable parser states these expressions have identical truth
values. This is a generic change shared by command and reply framing,not an
exception for one command,function or failed instruction.

The existing host protocol diagnostic covers complete,truncated,binary,
nested,pipelined and zero-padded inputs. Run it under ASan/UBSan on this
committed source,compile the three-root component with the same producer,
then retain its first ordinary/item19 report. Neither source equivalence
nor the diagnostic substitutes for actual admission. Preserve all rejected,
open and incomplete outcomes;no publication or timing is requested yet.
