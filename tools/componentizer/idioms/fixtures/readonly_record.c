// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
struct opaque;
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
__attribute__((noinline))
word v_read_address_guard(const struct opaque *view)
{
  word bits=(word)view;
  if (!view || (bits&7) || bits >= (word)-4095L) return 17;
  const struct record *data=(const struct record *)view;
  return *(const volatile word *)&data->value;
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(word *input)
{
  struct record data = {.value=input[1], .nested=0,
      .choice={.whole=input[2]}, .flag=input[3], .signed_flag=input[3] >> 7};
  const struct opaque *view=(const struct opaque *)&data;
  if (input[0]&4) view=(const struct opaque *)-5L;
  else if (input[0]&8) view=(void *)0;
  input[2]=v_read_address_guard(view);
  input[4] = v_readonly_record(&data, input[3]);
  input[5] = v_readonly_union((input[0] & 2) ? &data.choice : 0);
  return 0;
}
