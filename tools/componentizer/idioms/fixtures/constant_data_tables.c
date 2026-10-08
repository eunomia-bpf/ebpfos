// SPDX-License-Identifier: GPL-2.0-only
// Generic control: immutable pointer choices refer to real mutable data.
typedef unsigned long word;
struct object { word value; };
struct object first = { 0x123456789abcdefUL }, second = { 0x9876543210fedcbaUL };
static struct object * const pointers[] = { &first, &second, (void *)0 };
__attribute__((noinline)) word pointer_lookup(unsigned index)
{
  struct object *pointer = pointers[index];
  return pointer ? pointer->value : 0;
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input)
{
  input->result = pointer_lookup(input->argument[0] % 3);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
