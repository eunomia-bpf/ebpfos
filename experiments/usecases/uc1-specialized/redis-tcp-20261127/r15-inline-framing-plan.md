# Fifteenth version: keep framing and compaction in their bounded callers

Question (RQ7/RQ5): can the existing producer keep buffer-length relations
across the shared parser and compaction helpers when their C definitions
require inlining, instead of retaining separate BPF subprogram calls?

Report1991 gives a more useful failure location than another bulk-end
expression change. Receive stops at PC594, the command parser's next `$`
read at protocol.h:53, after the existing at>=n comparison. Send stops at
PC216 with the complete ordinary control recording an access at map end22640;
its retained terminal has no source marker, so its exact source is unknown.
The producer's bound entries retain rc_command_frame/rc_classify in receive
and rc_number/rc_reply_frame/rc_compact in send as outlined source helpers.
Inlining is a hypothesis about lost length relations, not a demonstrated
cause of either refusal or a claim that all range problems disappear.

Require inlining of the five pure framing/classification helpers and the
common stream compactor at their existing call sites. No statement, guard,
return, loop, bound, storage allocation, native callee, contract or checker
changes. The remaining component helpers retain their existing definitions.
The compiler and its options are unchanged. This is one shared source
mechanism for both streams, rather than another spelling of their arithmetic.

Use the existing host ASan/UBSan protocol diagnostic and three-root producer,
then this proposal's first ordinary/item19 report. Inspect actual emitted
subprograms to establish whether the inlining request survived production.
Keep the old objects and raw evidence as run data; the new component replaces
the active proposal. Report failed production or admission directly; do not
repeat1991 or publish an I/O root without its admission evidence. Even if
ordinary range checking improves, shared map identity/lifetime and the
independent item19 obligations remain unproven. No execution or timing is
submitted by this source step, and no gain is predicted.
