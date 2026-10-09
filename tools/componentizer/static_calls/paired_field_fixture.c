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

/* A public descriptor input remains open. Its initialized source objects
 * supply paired keys and values, rather than their Cartesian product. */
struct described_binding { struct static_call_key *key; callback fn; };
struct described_binding described_red={&__SCK__red,red_target};
struct described_binding described_blue={&__SCK__blue,blue_target};
void update_described(struct described_binding *binding) {
    __static_call_update(binding->key,0,binding->fn);
}
#ifdef DESCRIPTOR_KEY_STORE
void change_described_key(void) { described_blue.key=&__SCK__red; }
#endif
#ifdef DESCRIPTOR_UNKNOWN_STORE
void change_described(struct described_binding *binding,
                      struct static_call_key *key,callback fn) {
    binding->key=key;
    binding->fn=fn;
}
#endif

#ifdef DESCRIPTOR_KEY_COPY
void copy_described(void) {
    __builtin_memcpy(&described_blue,&described_red,sizeof(described_red));
}
#endif

#ifdef DESCRIPTOR_PARTIAL_KEY_WRITE
void partial_described_key(void) { *(unsigned char *)&described_blue.key=0; }
#endif
#ifdef DESCRIPTOR_ATOMIC_KEY_WRITE
void atomic_described_key(void) {
    struct static_call_key *expected=&__SCK__blue;
    __atomic_compare_exchange_n(&described_blue.key,&expected,&__SCK__red,0,
                                __ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);
}
#endif

static __attribute__((noinline)) void update_given(struct described_binding *binding,
                                                   callback fn) {
    __static_call_update(binding->key,0,fn);
}
void update_forwarded_descriptor(struct described_binding *binding) {
    update_given(binding,binding->fn);
}

#ifdef DESCRIPTOR_OTHER_FIELD_WRITE
void other_described_field(void) {
    *(unsigned long *)&described_blue.fn=(unsigned long)red_stored;
}
#endif
