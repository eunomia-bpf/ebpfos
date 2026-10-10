// SPDX-License-Identifier: GPL-2.0-only
// Generic controls: immutable integer cells and pointers to real mutable data.
typedef unsigned long word;
#ifdef PACKED_INTEGER_TABLES
static const unsigned char integer_table_8[255] = {
  241U, 128U, 19U, 162U, 53U, 196U, 87U, 230U,
  121U, 8U, 155U, 42U, 189U, 76U, 223U, 110U,
  225U, 112U, 3U, 146U, 37U, 180U, 71U, 214U,
  105U, 248U, 139U, 26U, 173U, 60U, 207U, 94U,
  209U, 96U, 243U, 130U, 21U, 164U, 55U, 198U,
  89U, 232U, 123U, 10U, 157U, 44U, 191U, 78U,
  193U, 80U, 227U, 114U, 5U, 148U, 39U, 182U,
  73U, 216U, 107U, 250U, 141U, 28U, 175U, 62U,
  177U, 64U, 211U, 98U, 245U, 132U, 23U, 166U,
  57U, 200U, 91U, 234U, 125U, 12U, 159U, 46U,
  161U, 48U, 195U, 82U, 229U, 116U, 7U, 150U,
  41U, 184U, 75U, 218U, 109U, 252U, 143U, 30U,
  145U, 32U, 179U, 66U, 213U, 100U, 247U, 134U,
  25U, 168U, 59U, 202U, 93U, 236U, 127U, 14U,
  129U, 16U, 163U, 50U, 197U, 84U, 231U, 118U,
  9U, 152U, 43U, 186U, 77U, 220U, 111U, 254U,
  113U, 0U, 147U, 34U, 181U, 68U, 215U, 102U,
  249U, 136U, 27U, 170U, 61U, 204U, 95U, 238U,
  97U, 240U, 131U, 18U, 165U, 52U, 199U, 86U,
  233U, 120U, 11U, 154U, 45U, 188U, 79U, 222U,
  81U, 224U, 115U, 2U, 149U, 36U, 183U, 70U,
  217U, 104U, 251U, 138U, 29U, 172U, 63U, 206U,
  65U, 208U, 99U, 242U, 133U, 20U, 167U, 54U,
  201U, 88U, 235U, 122U, 13U, 156U, 47U, 190U,
  49U, 192U, 83U, 226U, 117U, 4U, 151U, 38U,
  185U, 72U, 219U, 106U, 253U, 140U, 31U, 174U,
  33U, 176U, 67U, 210U, 101U, 244U, 135U, 22U,
  169U, 56U, 203U, 90U, 237U, 124U, 15U, 158U,
  17U, 160U, 51U, 194U, 85U, 228U, 119U, 6U,
  153U, 40U, 187U, 74U, 221U, 108U, 255U, 142U,
  1U, 144U, 35U, 178U, 69U, 212U, 103U, 246U,
  137U, 24U, 171U, 58U, 205U, 92U, 239U,
};
__attribute__((noinline)) word integer_lookup8(word index) { return integer_table_8[index]; }
static const unsigned short integer_table_16[100] = {
  57073U, 56704U, 55315U, 54434U, 54069U, 53188U, 51799U, 50918U,
  50553U, 63752U, 64667U, 61482U, 63421U, 60236U, 61151U, 57966U,
  59873U, 38256U, 37123U, 40338U, 39461U, 34484U, 33607U, 36822U,
  35945U, 45304U, 46475U, 47386U, 48813U, 41532U, 42959U, 43870U,
  45265U, 19552U, 18931U, 18050U, 16661U, 23972U, 22583U, 21702U,
  22361U, 27624U, 28283U, 25098U, 26013U, 31020U, 31935U, 28750U,
  31681U, 1872U, 739U, 3698U, 2053U, 5268U, 4391U, 7606U,
  7753U, 8920U, 10091U, 11258U, 11405U, 12316U, 13743U, 14654U,
  689U, 65088U, 64467U, 63330U, 61685U, 62340U, 60951U, 60070U,
  57657U, 58824U, 55387U, 56554U, 54141U, 55052U, 51871U, 52782U,
  52641U, 51504U, 46275U, 45138U, 49125U, 47988U, 42759U, 41878U,
  43049U, 44216U, 37195U, 38362U, 39533U, 40700U, 33679U, 34590U,
  38033U, 36896U, 28083U, 26946U,
};
__attribute__((noinline)) word integer_lookup16(word index) { return integer_table_16[index]; }
static const unsigned integer_table_32[61] = {
  2596069105U, 2596068736U, 2596067347U, 2596066466U, 2596066101U, 2596065220U, 2596063831U, 2596062950U,
  2596062585U, 2596075784U, 2596076699U, 2596073514U, 2596075453U, 2596072268U, 2596073183U, 2596069998U,
  2596071905U, 2596050288U, 2596049155U, 2596052370U, 2596051493U, 2596046516U, 2596045639U, 2596048854U,
  2596047977U, 2596057336U, 2596058507U, 2596059418U, 2596060845U, 2596053564U, 2596054991U, 2596055902U,
  2596057297U, 2596031584U, 2596030963U, 2596030082U, 2596028693U, 2596036004U, 2596034615U, 2596033734U,
  2596034393U, 2596039656U, 2596040315U, 2596037130U, 2596038045U, 2596043052U, 2596043967U, 2596040782U,
  2596043713U, 2596013904U, 2596012771U, 2596015730U, 2596014085U, 2596017300U, 2596016423U, 2596019638U,
  2596019785U, 2596020952U, 2596022123U, 2596023290U, 2596023437U,
};
__attribute__((noinline)) word integer_lookup32(word index) { return integer_table_32[index]; }
__attribute__((noinline)) word integer_lookup_multi(word a, word b, word c, word d)
{
  return integer_table_16[a] * 17UL + integer_table_16[b] * 31UL +
      integer_table_16[c] * 67UL + integer_table_16[d] * 127UL;
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input)
{
  input->result = integer_lookup_multi((input->argument[0] + input->argument[1]) % 100,
      input->argument[2] % 100, input->argument[3] % 100, input->argument[4] % 100);
  input->argument[3] = integer_lookup8((input->argument[2] + input->argument[3]) % 255);
  input->argument[4] = integer_lookup32(input->argument[4] % 61);
  return 0;
}
#else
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
#endif
char __v_license[] __attribute__((section("license"), used)) = "GPL";
