/* Source-flow controls: a guard filters its exact stored SSA value only. */
typedef long (*callback)(long);
struct input_ops { callback run; };
struct guarded_ops { callback run; };
struct unguarded_ops { callback run; };
struct mixed_ops { callback run; };
struct wrong_guard_ops { callback run; };
struct reloaded_ops { callback run; };
struct unknown_ops { callback run; };
struct unknown_guarded_ops { callback run; };
long guarded_add(long x) { return x + 3; }
long guarded_xor(long x) { return x ^ 7; }
struct input_ops input = { guarded_add };
struct guarded_ops guarded = { guarded_xor };
struct unguarded_ops unguarded = { guarded_xor };
struct mixed_ops mixed = { guarded_xor };
struct wrong_guard_ops wrong_guard = { guarded_xor };
struct reloaded_ops reloaded = { guarded_xor };
struct unknown_ops unknown = { guarded_add };
struct unknown_guarded_ops unknown_guarded = { guarded_xor };
void clear_input(void) { input.run = 0; }
void guarded_copy(void) {
    callback value = input.run;
    if (value) guarded.run = value;
}
void unguarded_copy(void) { unguarded.run = input.run; }
void mixed_copy(int checked) {
    callback value = input.run;
    if (!checked || value) mixed.run = value;
}
void mixed_guarded_copy(void) {
    callback value = input.run;
    if (value) mixed.run = value;
}
void wrong_guard_copy(callback other) {
    callback value = input.run;
    if (other) wrong_guard.run = value;
}
void reloaded_copy(void) {
    volatile struct input_ops *view = &input;
    if (view->run) reloaded.run = view->run;
}
void seed_unknown(callback value) { unknown.run = value; }
void clear_unknown(void) { unknown.run = 0; }
void unknown_guarded_copy(void) {
    callback value = unknown.run;
    if (value) unknown_guarded.run = value;
}
