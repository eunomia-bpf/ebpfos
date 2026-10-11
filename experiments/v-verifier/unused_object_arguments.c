// SPDX-License-Identifier: GPL-2.0-only
// Generic argument ABI control: source pointer inputs have no value uses.
typedef unsigned long word;
struct cell { word value; };
static volatile struct cell cells[5];
static volatile word evaluations;
__attribute__((noinline)) void object_configure(word seed) {
  for (unsigned i = 0; i < 5; ++i) cells[i].value = seed * (17 + i * 13) + i;
  evaluations = 0;
}
__attribute__((noinline)) word object_step(void) { return ++evaluations; }
__attribute__((noinline)) word object_observe(void) {
  return cells[0].value ^ cells[1].value * 3 ^ cells[2].value * 5 ^
         cells[3].value * 7 ^ cells[4].value * 11 ^ evaluations * 1009;
}
__attribute__((noinline)) word object_ignore(const volatile struct cell *a,
    const volatile struct cell *b, const volatile struct cell *c,
    const volatile struct cell *d, const volatile struct cell *e, unsigned flags) {
  return (word)flags * 31 + 7;
}
struct input { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  word seed = input->argument[1] * 1009 + input->argument[2];
  object_configure(seed);
  unsigned flags = (unsigned)input->argument[0];
  word value = object_ignore((object_step() & 1) ? &cells[0] : &cells[1],
      (object_step() & 1) ? &cells[1] : &cells[2], &cells[2], &cells[3], 0, flags);
  input->argument[3] = value;
  input->argument[4] = object_observe();
  input->result = value ^ input->argument[4] * 67;
  return 0;
}
