# Eighth source version: cgroup premise and non-wrapping buffer capacity

R7 report 1958 found a sock-to-tcp_sock extent violation at the new urgent-data
read (728-byte sock versus offset1414) and an unbounded output-buffer offset.
All failures and the close-only ordinary success remain in r7-result.json.

The version already applies exclusively to the Redis server cgroup. For the
retained standalone Redis process with no replication/outbound TCP, every
TCP receive/send is its server path. R8 removes the redundant port/family
filter; clients and peer services remain in other cgroups with image bodies.
It also omits the extra tcp_sock urgent-data read. The application premise is
ordinary nonblocking read(2) and the retained benchmark TCP clients, which
send no urgent data or ancillary requests. This does not authorize applying
the component to a generic Redis deployment with arbitrary socket modes.

Both input and output assembly now express capacity as n <= RC_FRAME and
stored_length <= RC_FRAME - n before copying. Unlike n > RC_FRAME - length,
this form never subtracts an unchecked map length and cannot pass because of
unsigned subtraction wrap. For valid component-owned lengths it implements
the same capacity and same disable-on-oversize behavior. The bounds are the
existing frame capacity, not a loop/timing threshold or a verifier setting.
It adds no external admission rule, contracts or fabricated pointer extent.
No runtime instrumentation is added. Compile through the existing producer,
then retain ordinary and standalone site results; no execution is authorized
by producer completion alone.

Report1960: close ordinary verified; both I/O normal controls rejected -13.
Their verbose attempts exhausted log space (-28), so individual full terminal
and processed totals are unavailable. Parallel normal stderr retains map-end
and unbounded-offset failures but does not prove per-root attribution. The
site report rejects all roots. Keep every failure and incomplete field;
producer/report success is not admission. Next source work must preserve
buffer extent and offset relations across framing and map-field reloads,
without inventing callee contracts or raising frozen verifier budgets.
