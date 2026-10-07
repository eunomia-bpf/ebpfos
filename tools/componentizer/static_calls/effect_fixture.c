/* Call results keep their own actual arguments, including branch conditions. */
typedef long (*callback)(long);
struct static_call_key { void *func; unsigned long type; };
long red_target(long x) { return x + 7; }
long blue_target(long x) { return x ^ 85; }
extern long __SCT__red(long), __SCT__blue(long);
struct static_call_key __SCK__red = {red_target,1};
struct static_call_key __SCK__blue = {blue_target,1};
extern void __static_call_update(struct static_call_key *,void *,void *);
__attribute__((noinline)) callback choose_callback(unsigned which) {
    return which ? blue_target : red_target;
}
void update_red(void) { __static_call_update(&__SCK__red,__SCT__red,choose_callback(0)); }
void update_blue(void) { __static_call_update(&__SCK__blue,__SCT__blue,choose_callback(1)); }
static __attribute__((noinline)) void update_pair(struct static_call_key *key, void *tramp, callback fn) {
    __static_call_update(key,tramp,fn);
}
void update_both(void) {
    update_pair(&__SCK__red,__SCT__red,red_target);
    update_pair(&__SCK__blue,__SCT__blue,blue_target);
}
struct tracepoint { struct static_call_key *static_call_key; callback iterator; };
struct tracepoint red_tracepoint={&__SCK__red,red_target};
struct tracepoint blue_tracepoint={&__SCK__blue,blue_target};
extern int tracepoint_probe_register(struct tracepoint *,void *,void *);
static __attribute__((noinline)) void register_pair(struct tracepoint *tp,callback fn) {
    tracepoint_probe_register(tp,fn,0);
}
void register_both(void) {
    register_pair(&red_tracepoint,red_target);
    register_pair(&blue_tracepoint,blue_target);
}
