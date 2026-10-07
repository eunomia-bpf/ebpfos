/* Mutable source fields are candidate dependencies, never a closed set. */
struct static_call_key { void *func; unsigned long type; };
struct operations { long (*run)(long); long (*other)(long); };
long field_add(long x) { return x + 7; }
long field_xor(long x) { return x ^ 85; }
long field_stored(long x) { return x - 3; }
long field_argument(long x) { return x + 11; }
long other_field(long x) { return x * 5; }
long other_object(long x) { return x - 19; }
struct operations first = { field_add, other_field };
struct operations second = { field_xor, other_field };
extern long __SCT__table(long), __SCT__specific(long);
struct static_call_key __SCK__table = { field_add, 1 };
struct static_call_key __SCK__specific = { field_add, 1 };
extern void __static_call_update(struct static_call_key *, void *, void *);
void update_table(struct operations *table) {
    __static_call_update(&__SCK__table, __SCT__table, table->run);
}
void update_specific(void) {
    __static_call_update(&__SCK__specific, __SCT__specific, first.run);
}
void store_field(struct operations *table) { table->run = field_stored; }
__attribute__((noinline)) void store_argument(struct operations *table,
                                              long (*value)(long)) {
    table->run = value;
}
void argument_caller(struct operations *table) {
    store_argument(table, field_argument);
}
void store_other_object(void) { second.run = other_object; }
long table_caller(long x) { return __SCT__table(x); }
long specific_caller(long x) { return __SCT__specific(x); }
