/* Generic static-call NULL-state controls, not kernel execution. */
struct static_call_key { void *func; unsigned long type; };
unsigned null_sink;
void void_target(unsigned value) { null_sink = value; }
void unused_void(unsigned value) { null_sink = value + 1; }
unsigned read_target(unsigned value) { return value + 3; }
extern void __static_call_update(struct static_call_key *, void *, void *);
extern void __SCT__null_void(unsigned), __SCT__null_open(unsigned), __SCT__nonnull_void(unsigned);
extern unsigned __SCT__null_read(unsigned);
struct static_call_key __SCK__null_void = { 0, 1 };
struct static_call_key __SCK__null_open = { 0, 1 };
struct static_call_key __SCK__null_read = { 0, 1 };
struct static_call_key __SCK__nonnull_void = { void_target, 1 };
void install_void(void) { __static_call_update(&__SCK__null_void, __SCT__null_void, void_target); }
void reset_void(void) { __static_call_update(&__SCK__null_void, __SCT__null_void, 0); }
void install_read(void) { __static_call_update(&__SCK__null_read, __SCT__null_read, read_target); }
void install_open(void) { __static_call_update(&__SCK__null_open, __SCT__null_open, void_target); }
void update_open_void(void *value) { __static_call_update(&__SCK__null_open, __SCT__null_open, value); }
__attribute__((noinline)) unsigned argument_effect(void) { return ++null_sink; }
void null_caller(void) { __SCT__null_void(argument_effect()); }
void nonnull_caller(unsigned value) { __SCT__nonnull_void(value); }
void (*null_reference(void))(unsigned) { return __SCT__null_void; }
void *source_query(void) { return __SCK__null_void.func; }
