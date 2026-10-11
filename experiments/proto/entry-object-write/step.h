/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline unsigned step_effect(__u64 value, unsigned slot, unsigned generation) {
 struct answer *a = body_answer();
 if (slot) { a->second = helper_value(value, generation); a->new_b += generation; }
 else { a->first = helper_value(value, generation); a->new_a += generation; }
 a->helper_calls++; return 0;
}
