// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic unused-input ABI control; operation-table contents are never read.
typedef unsigned long word;
typedef word (*callback)(void *,void *,void *,void *,void *,word);
struct operations { callback target; word flags; };
struct input { word argument[5],result; };
char control_license[] __attribute__((section("license"),used))="GPL";
static volatile word effects;
__attribute__((noinline)) word ignored_inputs(void *a,void *b,void *c,
    void *d,void *e,word n) {
  return (n*0x9e3779b97f4a7c15UL)^17;
}
static const struct operations operations={ignored_inputs,19};
__attribute__((noinline)) word table_identity(void *address) {
  return address==(void *)&operations;
}
static void *observe(word value) { ++effects;return (void *)value; }
__attribute__((section("syscall"),noinline)) int __v_scalar_driver(struct input *input) {
  effects=input->argument[3];
  word value=ignored_inputs(observe(input->argument[0]),observe(input->argument[1]),
      observe(input->argument[2]),observe(input->argument[3]),observe(input->argument[4]),
      input->argument[0]^input->argument[1]);
  input->result=value^table_identity((void *)input->argument[2]);
  input->argument[4]=effects;
  return 0;
}
