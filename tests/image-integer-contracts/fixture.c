// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Private storage for testing a generated caller contract, not a Linux entry.
typedef unsigned long u64;
struct buffer { u64 input, cells[8], seen; unsigned char padding[944]; };
struct buffer fixture_storage;
__attribute__((noinline)) u64 bounded(u64 index)
{
  fixture_storage.cells[index]++;
  fixture_storage.seen=index;
  return fixture_storage.cells[index];
}
__attribute__((section("syscall"))) int fixture_run(void *context)
{
  bounded(fixture_storage.input&7);
  return 0;
}
char fixture_license[] __attribute__((section("license")))="GPL";
