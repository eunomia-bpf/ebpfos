/* Mutable field producers retain their object/value pairing. */
typedef long (*callback)(long);
struct static_call_key { void *func; unsigned long type; };
struct operations { callback run; };
long red_target(long x) { return x+7; }
long blue_target(long x) { return x^85; }
long red_stored(long x) { return x+11; }
long blue_stored(long x) { return x-19; }
struct operations red={red_target},blue={blue_target};
extern long __SCT__red(long),__SCT__blue(long);
struct static_call_key __SCK__red={red_target,1},__SCK__blue={blue_target,1};
extern void __static_call_update(struct static_call_key *,void *,void *);
static __attribute__((noinline)) void assign(struct operations *ops,callback fn) { ops->run=fn; }
void assign_both(void) {
    assign(&red,red_stored);
    assign(&blue,blue_stored);
}
static __attribute__((noinline)) void update_from(struct static_call_key *key,void *tramp,
                                                const struct operations *ops) {
    __static_call_update(key,tramp,ops->run);
}
void update_both(void) {
    update_from(&__SCK__red,__SCT__red,&red);
    update_from(&__SCK__blue,__SCT__blue,&blue);
}
long red_caller(long x) { return __SCT__red(x); }
long blue_caller(long x) { return __SCT__blue(x); }
