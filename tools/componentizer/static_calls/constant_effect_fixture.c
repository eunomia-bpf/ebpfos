/* Private returns retain one constant object's projected source fields. */
typedef long (*callback)(long);
struct static_call_key { void *func; unsigned long type; };
long red_target(long x) { return x+7; }
long blue_target(long x) { return x^85; }
extern long __SCT__red(long),__SCT__blue(long);
struct static_call_key __SCK__red={red_target,1},__SCK__blue={blue_target,1};
struct tracepoint { struct static_call_key *static_call_key; callback iterator; };
struct tracepoint red_tracepoint={&__SCK__red,red_target};
struct tracepoint blue_tracepoint={&__SCK__blue,blue_target};
struct event_class { callback probe; };
struct event_call { struct tracepoint *tp; const struct event_class *class; };
const struct event_class red_class={red_target},blue_class={blue_target};
const struct event_call red_event={&red_tracepoint,&red_class};
const struct event_call blue_event={&blue_tracepoint,&blue_class};
extern void __static_call_update(struct static_call_key *,void *,void *);
extern int tracepoint_probe_register(struct tracepoint *,void *,void *);
extern int tracepoint_probe_register_prio_may_exist(struct tracepoint *,void *,void *,int);
static __attribute__((noinline)) const struct event_call *choose_event(unsigned which) {
    return which ? &blue_event : &red_event;
}
static __attribute__((noinline)) callback event_probe(const struct event_call *call) {
    return call->class->probe;
}
static __attribute__((noinline)) struct tracepoint *event_tracepoint(const struct event_call *call) {
    return call->tp;
}
static __attribute__((noinline)) void register_event(const struct event_call *call) {
    tracepoint_probe_register(event_tracepoint(call),event_probe(call),0);
}
void register_both(void) {
    register_event(choose_event(0));
    register_event(choose_event(1));
}
void register_may_exist(void) {
    tracepoint_probe_register_prio_may_exist(&red_tracepoint,red_target,0,0);
    tracepoint_probe_register_prio_may_exist(&blue_tracepoint,blue_target,0,0);
}
void update_both(void) {
    __static_call_update(&__SCK__red,__SCT__red,event_probe(choose_event(0)));
    __static_call_update(&__SCK__blue,__SCT__blue,event_probe(choose_event(1)));
}
long red_caller(long x) { return __SCT__red(x); }
long blue_caller(long x) { return __SCT__blue(x); }
