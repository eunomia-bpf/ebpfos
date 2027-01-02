// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
#ifdef __bpf__
extern _Bool bpf_numeric_comparison(unsigned,word,word)
    __asm__("llvm.bpf.compare.i64.i64");
#endif
struct opaque;
union value { word whole; unsigned char bytes[8]; };
struct record {
  word value;
  const word *nested;
  union value choice;
  unsigned flag:7;
  int signed_flag:9;
};
struct scalar_buffer { word values[3]; };
static word updates_enabled;
__attribute__((noinline))
word v_retained_writer(struct scalar_buffer *data, word seed)
{
  if (updates_enabled) data->values[0] = seed;
  return seed * 17 + (seed >> 7) * 257;
}
__attribute__((noinline))
word v_retained_reader(struct scalar_buffer *data, word seed)
{
  if (updates_enabled) data->values[1] = seed;
  return data->values[2] ^ (seed * 67);
}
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
__attribute__((noinline))
word v_read_numeric_comparison(const struct record *data,word limit)
{
  word count=((word)data&7)+limit;
  // BPF O2 uses this comparison intrinsic in WK's folio_pte_batch.
  // Exercise that representation explicitly while the native oracle keeps
  // the ordinary unsigned comparison with the same predicate and operands.
#ifdef __bpf__
  if (bpf_numeric_comparison(34,count,1UL))
#else
  if (count>1)
#endif
    return *(const volatile word *)&data->value;
  return data->choice.whole;
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(word *input)
{
  if (input[0] & 256) {
    struct scalar_buffer target = {{input[1], input[2], input[3]}};
    word seed = input[0] ^ input[4];
    input[5] = v_retained_writer(&target, seed) ^
        v_retained_reader(&target, seed + input[1]);
    input[2] = target.values[0];
    input[3] = target.values[1];
    input[4] = target.values[2];
    return 0;
  }
  struct record data = {.value=input[1], .nested=0,
      .choice={.whole=input[2]}, .flag=input[3], .signed_flag=input[3] >> 7};
  const struct opaque *view=(const struct opaque *)&data;
  if (input[0]&4) view=(const struct opaque *)-5L;
  else if (input[0]&8) view=(void *)0;
  input[2]=v_read_address_guard(view);
  input[3]=v_read_numeric_comparison(&data,input[0]&63);
  input[4] = v_readonly_record(&data, input[3]);
  input[5] = v_readonly_union((input[0] & 2) ? &data.choice : 0);
  return 0;
}
