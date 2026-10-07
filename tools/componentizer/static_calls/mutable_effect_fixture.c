/* A mutable descriptor does not establish one registration destination. */
typedef long (*callback)(long);
struct static_call_key { void *func; unsigned long type; };
long red_target(long x) { return x+7; }
long blue_target(long x) { return x^85; }
extern long __SCT__red(long),__SCT__blue(long);
struct static_call_key __SCK__red={red_target,1},__SCK__blue={blue_target,1};
struct tracepoint { struct static_call_key *static_call_key; callback iterator; };
struct tracepoint red_tracepoint={&__SCK__red,red_target};
struct tracepoint blue_tracepoint={&__SCK__blue,blue_target};
struct event_call { struct tracepoint *tp; callback probe; };
struct event_call mutable_event={&red_tracepoint,red_target};
extern int tracepoint_probe_register(struct tracepoint *,void *,void *);
static __attribute__((noinline)) void register_event(const struct event_call *call) {
    tracepoint_probe_register(call->tp,call->probe,0);
}
void register_mutable(void) { register_event(&mutable_event); }
void store_event(struct tracepoint *tp,callback probe) {
    mutable_event.tp=tp;mutable_event.probe=probe;
}
