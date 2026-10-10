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

#ifdef REGISTRATION_PAIR_CONTROL
/* Registration reads its destination and callback from the same mutable
 * descriptor, with the callback behind a second pointer field. */
struct tracepoint { struct static_call_key *static_call_key; callback iterator; };
struct tracepoint red_tracepoint={&__SCK__red,red_target};
struct tracepoint blue_tracepoint={&__SCK__blue,blue_target};
long red_probe(long x) { return x+101; }
long blue_probe(long x) { return x-103; }
#if defined(REGISTRATION_ERASED_PROBE) || defined(REGISTRATION_ERASED_PROBE_STORE)
typedef void *stored_probe;
#else
typedef callback stored_probe;
#endif
struct probe_class { stored_probe probe; };
#ifdef REGISTRATION_CONST_OBJECTS
#define EVENT_STORAGE const
#else
#define EVENT_STORAGE
#endif
EVENT_STORAGE struct probe_class red_class={red_probe},blue_class={blue_probe};
struct traced_event { struct tracepoint *tp; const struct probe_class *class; };
EVENT_STORAGE struct traced_event red_event={&red_tracepoint,&red_class};
EVENT_STORAGE struct traced_event blue_event={&blue_tracepoint,&blue_class};
#ifdef REGISTRATION_ERASED_PROBE_STORE
void change_erased_probe(void) { red_class.probe=blue_probe; }
#endif
extern void tracepoint_probe_register(struct tracepoint *,callback,void *);
void register_descriptor(const struct traced_event *event) {
    tracepoint_probe_register(event->tp,event->class->probe,0);
}
#ifdef REGISTRATION_TP_STORE
void change_event_tp(void) { blue_event.tp=&red_tracepoint; }
#endif
#ifdef REGISTRATION_CLASS_STORE
void change_event_class(void) { red_event.class=&blue_class; }
#endif
#ifdef REGISTRATION_CLASS_COPY
void copy_event_class(void) {
    __builtin_memcpy(&red_event.class,&blue_event.class,sizeof(red_event.class));
}
#endif
#ifdef REGISTRATION_UNKNOWN_STORE
void change_event(struct traced_event *event,struct tracepoint *tp,
                  const struct probe_class *class) { event->tp=tp; event->class=class; }
#endif
#ifdef REGISTRATION_TP_COPY
void copy_event(void) { __builtin_memcpy(&red_event,&blue_event,sizeof(red_event)); }
#endif
#ifdef REGISTRATION_PARTIAL_TP
void partial_event_tp(void) { *(unsigned char *)&red_event.tp=0; }
#endif
#ifdef REGISTRATION_ATOMIC_TP
void atomic_event_tp(void) {
    struct tracepoint *expected=&red_tracepoint;
    __atomic_compare_exchange_n(&red_event.tp,&expected,&blue_tracepoint,0,
                                __ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);
}
#endif
#endif
