// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
__attribute__((noinline))
word v_readonly_bytes(const unsigned char *bytes, word start)
{
  if (!bytes) return 123;
  word answer = 0;
  start &= 7;
  for (word i = 0; i < 8; ++i)
    answer = answer * 257 + bytes[start + i];
  return answer;
}
__attribute__((noinline))
word v_readonly_void(const void *data)
{
  if (!data) return 9;
  return *(const word *)data;
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(word *input)
{
  word bytes[2] = {input[1], input[2]};
  word first = v_readonly_bytes((input[0] & 1) ? (const unsigned char *)bytes : 0, input[3]);
  word second = v_readonly_void((input[0] & 2) ? bytes : 0);
  input[4] = first;
  input[5] = second;
  return 0;
}
