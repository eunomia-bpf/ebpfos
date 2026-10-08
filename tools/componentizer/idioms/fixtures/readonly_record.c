// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
union value { word whole; unsigned char bytes[8]; };
struct record {
  word value;
  const word *nested;
  union value choice;
  unsigned flag:7;
  int signed_flag:9;
};
__attribute__((noinline))
word v_readonly_record(const struct record *data, word start)
{
  return data->value + (word)data->signed_flag * 257 +
      data->flag * 17 + data->choice.bytes[start & 7];
}
__attribute__((noinline))
word v_readonly_union(const union value *data)
{
  if (!data) return 9;
  return data->whole ^ 0x9e3779b97f4a7c15UL;
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(word *input)
{
  struct record data = {.value=input[1], .nested=0,
      .choice={.whole=input[2]}, .flag=input[3], .signed_flag=input[3] >> 7};
  input[4] = v_readonly_record(&data, input[3]);
  input[5] = v_readonly_union((input[0] & 2) ? &data.choice : 0);
  return 0;
}
