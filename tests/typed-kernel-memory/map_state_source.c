// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Ordinary private globals: no substitute for native kernel objects. */
struct words { unsigned long a,b,c,d; };
struct io { struct words input, output; };
unsigned long counter=0x12345;
unsigned long accumulated;
const volatile unsigned long factor=17;
__attribute__((noinline)) unsigned store_test(struct io *io) {
  if (!io) return 0;
  counter=counter*factor+io->input.a;
  accumulated+=io->input.a^counter;
  io->output=io->input;
  io->output.a=counter;
  io->output.c=factor;
  io->output.d=accumulated;
  return (unsigned)(counter+accumulated);
}
