/* Compiler controls, not configured-image source credit. */
struct static_call_key { void *func; unsigned long type; };
__attribute__((noinline)) long target_add(long x) { return x + 7; }
__attribute__((noinline)) long target_xor(long x) { return x ^ 0x55; }
extern long __SCT__sample(long);
struct static_call_key __SCK__sample = { target_add, 1 };
extern void __static_call_update(struct static_call_key *, void *, void *);
__attribute__((noinline)) long caller(long x) { return __SCT__sample(x) * 3; }
void update(int which) {
    __static_call_update(&__SCK__sample, __SCT__sample,
                         which ? target_add : target_xor);
}
extern long __SCT__open(long);
struct static_call_key __SCK__open = { target_add, 1 };
void update_open(void *target) {
    __static_call_update(&__SCK__open, __SCT__open, target);
}
long open_caller(long x) { return __SCT__open(x); }
