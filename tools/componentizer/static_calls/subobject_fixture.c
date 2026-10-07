/* Initializer and store leaves retain their nominal type inside holders. */
typedef long (*callback)(long);
struct static_call_key { void *func; unsigned long type; };
struct methods { unsigned long tag; callback run; };
long first_target(long x) { return x+7; }
long second_target(long x) { return x^85; }
long stored_target(long x) { return x-19; }
union carrier { struct methods event; unsigned char bytes[16]; };
union carrier wrapped={.event={1,first_target}};
struct holder { unsigned long prefix; struct methods event; };
struct holder nested={0,{1,second_target}};
extern long __SCT__nested(long);
struct static_call_key __SCK__nested={first_target,1};
extern void __static_call_update(struct static_call_key *,void *,void *);
void update_from(const struct methods *ops) {
    __static_call_update(&__SCK__nested,__SCT__nested,ops->run);
}
void store_nested(void) { nested.event.run=stored_target; }
long caller(long x) { return __SCT__nested(x); }
