// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic controls: immutable integer cells and pointers to real mutable data.
typedef unsigned long word;
#ifdef RECORD_FIELD_ACCESS
typedef void (*callback)(void);
static volatile struct { word untouched, guard; callback handler; unsigned tail; } field_records[4];
__attribute__((noinline)) void field_configure(word guard, callback initial) {
  for (unsigned i = 0; i < 4; ++i) {
    field_records[i].guard = guard + i * 17;
    field_records[i].handler = initial;
    field_records[i].tail = (unsigned)(guard ^ (i * 67 + 31));
  }
}
__attribute__((noinline)) word field_update(unsigned index, callback handler) {
  callback old = field_records[index].handler;
  if (old != handler) field_records[index].handler = handler;
  return (word)old;
}
__attribute__((noinline)) word field_read(unsigned index) {
  return field_records[index].guard ^ (word)field_records[index].handler ^
      ((word)field_records[index].tail << 32);
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 4);
  field_configure(input->argument[1], (callback)input->argument[2]);
  word old = field_update(index, (callback)input->argument[3]);
  word again = field_update(index, (callback)input->argument[3]);
  word changed = field_read(index), neighbor = field_read((index + 1) % 4);
  input->argument[3] = old;
  input->argument[4] = again;
  input->result = changed ^ (neighbor * 1009) ^ input->argument[4];
  return 0;
}
#elif defined(SELECTED_ALLOCATIONS)
static volatile word choice_a[8], choice_b[8];
__attribute__((noinline)) void choice_configure(word bits, word salt) {
  for (unsigned i = 0; i < 8; ++i) {
    choice_a[i] = bits ^ (salt * 1009 + i * 17);
    choice_b[i] = bits + salt * 31 + i * 67;
  }
}
__attribute__((noinline)) word choice_update(unsigned index, word bits, word which) {
  volatile word *array = (which & 1) ? choice_a : choice_b;
  word old = array[index];
  array[index] = bits;
  return old;
}
__attribute__((noinline)) word choice_read(unsigned index, word which) {
  volatile word *array = (which & 1) ? choice_a : choice_b;
  return array[index];
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 8);
  word which = input->argument[2];
  choice_configure(input->argument[1], input->argument[3]);
  word old = choice_update(index, input->argument[4], which);
  word changed = choice_read(index, which);
  word other = choice_read(index, which ^ 1);
  input->argument[3] = old;
  input->argument[4] = changed;
  input->result = other ^ (old * 67) ^ changed;
  return 0;
}
#elif defined(GLOBAL_RECORD_ATOMICS)
static volatile struct {
  word prefix;
  unsigned counter[3], tail;
} atomic_record;
__attribute__((noinline)) void atomic_configure(word bits, word salt) {
  atomic_record.prefix = salt;
  atomic_record.counter[0] = (unsigned)(bits ^ (salt * 1009 + 17));
  atomic_record.counter[1] = (unsigned)(bits + salt * 31 + 47);
  atomic_record.counter[2] = (unsigned)(bits * 67 ^ (salt + 79));
  atomic_record.tail = (unsigned)(bits + salt * 109);
}
__attribute__((noinline)) unsigned atomic_update(unsigned index, unsigned bits) {
  return __atomic_fetch_add(&atomic_record.counter[index], bits, __ATOMIC_SEQ_CST);
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 3);
  atomic_configure(input->argument[1], input->argument[2]);
  unsigned a = atomic_update(index, (unsigned)input->argument[3]);
  unsigned b = atomic_update(index, (unsigned)input->argument[4]);
  unsigned c = atomic_update(index, 0);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = (word)c ^ ((word)b << 32) ^ a;
  return 0;
}
#elif defined(GLOBAL_RECORD_ALLOCATION)
struct integer_cell { word tag; struct { word value; } counter; };
static volatile struct {
  struct integer_cell rows[3];
  word tail_tag, tail_value;
} record_storage;
__attribute__((noinline)) void allocation_configure(word bits, word salt) {
  record_storage.rows[0].counter.value = bits ^ (salt * 1009 + 17);
  record_storage.rows[1].counter.value = bits + salt * 31 + 47;
  record_storage.rows[2].counter.value = bits * 67 ^ (salt + 79);
  record_storage.tail_value = bits + salt * 109;
}
__attribute__((noinline)) word allocation_read(unsigned index) {
  return record_storage.rows[index].counter.value;
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 3);
  allocation_configure(input->argument[1], input->argument[2]);
  word a = allocation_read(index);
  allocation_configure(input->argument[3], input->argument[4]);
  word b = allocation_read((index + 1) % 3);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = a ^ (b * 67);
  return 0;
}
#elif defined(COMBINED_RECORD_INDICES)
struct scalar_record { unsigned short low, high; unsigned flags; word value; };
static volatile struct scalar_record mutable_records[3];
__attribute__((noinline)) void record_configure(unsigned index, word bits, word salt) {
  mutable_records[index].low = (unsigned short)bits;
  mutable_records[index].high = (unsigned short)(bits >> 32);
  mutable_records[index].flags = (unsigned)salt;
  mutable_records[index].value = bits ^ (salt * 1009 + 17);
}
__attribute__((noinline)) word record_read(unsigned index) {
  return mutable_records[index].value + mutable_records[index].low +
      17UL * mutable_records[index].high + 31UL * mutable_records[index].flags;
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 3);
  record_configure(index, input->argument[1], input->argument[2]);
  word a = record_read(index);
  unsigned next = (index + 1) % 3;
  record_configure(next, input->argument[3], input->argument[4]);
  word b = record_read(next);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = a ^ (b * 67);
  return 0;
}
#elif defined(PACKED_CELL_BOUNDS)
#define CELLS 0, 1, 7, 19, 31, 47, 63, 79, 97, 113, 127, 130, 107, 23, 2, 61
static const unsigned char packed_first[256] = {
  CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS,
  CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS
};
static const unsigned char packed_second[137] = {
  CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS, CELLS,
  130, 127, 113, 97, 79, 63, 47, 31, 19
};
#undef CELLS
static word packed_payload[131];
static volatile word packed_effect;
__attribute__((noinline)) void packed_configure(word salt) {
  for (word i = 0; i < 131; ++i) packed_payload[i] = salt ^ (i * 1009 + 17);
}
__attribute__((noinline)) word packed_lookup(word index, word condition) {
  const unsigned char *table;
  if (condition & 1) {
    table = packed_first;
    index &= 255;
    packed_effect = condition + 17;
  } else {
    table = packed_second;
    index %= 137;
    packed_effect = condition + 31;
  }
  return packed_payload[table[index]] ^ packed_effect;
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  packed_configure(input->argument[1]);
  word a = packed_lookup(input->argument[0], input->argument[2]);
  word b = packed_lookup(input->argument[3], input->argument[2] ^ 1);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = a + 17*b;
  return 0;
}
#elif defined(ZERO_RECORD_SENTINELS)
// The allocation continues past each real terminator. Stopping at its size
// would visit extra rows and produce different first/last/missing results.
static const char record_marker;
struct zero_record { const char *tag; unsigned key, value; };
#define ZROW(k) { &record_marker, k, 17*(k)+3 }
static const struct zero_record zero_records[] = {
  ZROW(0), ZROW(1), ZROW(2), ZROW(3), ZROW(4), ZROW(5),
  ZROW(6), ZROW(7), ZROW(8), ZROW(9), ZROW(10), ZROW(11),
  ZROW(12), ZROW(13), ZROW(14), ZROW(15), ZROW(16), ZROW(17),
  ZROW(18), ZROW(19), ZROW(20), {0, 0, 0}, ZROW(22), ZROW(23)
};
static const struct zero_record short_records[] = {
  ZROW(0), ZROW(1), ZROW(2), {0, 0, 0}, ZROW(4), ZROW(5)
};
#undef ZROW
#define ZERO_LOOKUP(name, table) \
__attribute__((noinline)) word name(word key, word salt) { \
  const struct zero_record *row = table; \
  _Pragma("clang loop unroll(disable)") \
  for (; row->tag; ++row) \
    if (row->key == key) return row->value + salt; \
  return (word)-22; \
}
ZERO_LOOKUP(zero_record_lookup, zero_records)
ZERO_LOOKUP(zero_record_short, short_records)
#undef ZERO_LOOKUP
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  word a = zero_record_lookup(input->argument[0] % 24, input->argument[1]);
  word b = zero_record_short(input->argument[2] % 6, input->argument[3]);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = a ^ (b * 257) ^ input->argument[1];
  return 0;
}
#elif defined(SELECTED_SCALAR_TABLES)
static const word selected_first[10] = {17, 31, 59, 101, 173, 257, 383, 509, 769, 1021};
static const word selected_second[10] = {19, 37, 61, 103, 179, 263, 389, 521, 773, 1031};
static volatile word selected_state;
__attribute__((noinline)) word selected_configure(word seed) {
  selected_state = seed;
  return seed % 10;
}
__attribute__((noinline)) word selected_read(word index) {
  const word *table = (selected_state & 1) ? selected_first : selected_second;
  return table[index];
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  word index = selected_configure(input->argument[0]);
  word a = selected_read(index);
  index = selected_configure(input->argument[1]);
  word b = selected_read(index);
  input->argument[3] = a;
  input->argument[4] = b;
  input->result = a + 17*b + selected_state;
  return 0;
}
#elif defined(CHAINED_SCALAR_TABLES)
static const unsigned char byte_rows[3][65] = {
  "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",
  "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_",
  "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+,",
};
struct pair { unsigned low, high; };
static const struct pair record_rows[16][2] = {
  {{3,7},{20,38}}, {{37,69},{54,100}}, {{71,131},{88,162}}, {{105,193},{122,224}},
  {{139,255},{156,286}}, {{173,317},{190,348}}, {{207,379},{224,410}}, {{241,441},{258,472}},
  {{275,503},{292,534}}, {{309,565},{326,596}}, {{343,627},{360,658}}, {{377,689},{394,720}},
  {{411,751},{428,782}}, {{445,813},{462,844}}, {{479,875},{496,906}}, {{513,937},{530,968}},
};
__attribute__((noinline)) word chained_byte(word row, word column) {
  const unsigned char *p = byte_rows[row];
  return p[column];
}
__attribute__((noinline)) word record_cell(word row, word column, word field) {
  const struct pair *p = &record_rows[row][column];
  return p->high ^ field;
}
__attribute__((noinline)) word record_four(word row) {
  const struct pair *p = record_rows[row];
  return p[0].low + 17UL*p[0].high + 31UL*p[1].low + 67UL*p[1].high;
}
struct request { word input[5], result; };
__attribute__((section("syscall"), used)) int __v_scalar_driver(struct request *request) {
  word a = chained_byte(request->input[0] % 3, request->input[1] % 65);
  word b = record_cell(request->input[2] & 15, request->input[3] & 1, request->input[4]);
  word c = record_four(request->input[0] & 15);
  request->input[3] = a;
  request->input[4] = b;
  request->result = a + 17*b + 31*c;
  return 0;
}
#elif defined(NESTED_POINTER_TABLES)
static const word nested_a[8] = {11, 23, 37, 41, 59, 61, 73, 89};
static const word nested_b[8] = {101, 103, 107, 109, 113, 127, 131, 137};
static const word nested_c[8] = {149, 151, 157, 163, 167, 173, 179, 181};
static const word *const nested_small[3][4] = {
  {0, nested_a, nested_b, 0},
  {nested_c, nested_b, 0, nested_a},
  {nested_b, 0, nested_c, nested_a},
};
static const word *const nested_large[32][4] = {
  [0] = {0, nested_a, nested_b, 0},
  [2] = {nested_c, nested_b, 0, nested_a},
  [7] = {nested_b, 0, nested_c, nested_a},
  [11] = {nested_a, nested_b, nested_c, 0},
  [16] = {nested_b, nested_b, nested_b, nested_b},
  [23] = {nested_c, nested_c, nested_c, nested_c},
  [31] = {nested_a, nested_b, nested_c, nested_a},
};
__attribute__((noinline)) word nested_lookup_small(word row, word column, word index) {
  const word *p = nested_small[row][column];
  return p ? p[index & 7] : 0;
}
__attribute__((noinline)) word nested_lookup_large(word row, word column, word index) {
  const word *p = nested_large[row][column];
  return p ? p[index & 7] : 0;
}
__attribute__((noinline)) word nested_row_first(word row, word index) {
  const word *p = nested_large[row][0];
  return p ? p[index & 7] : 0;
}
struct request { word input[5], result; };
__attribute__((section("syscall"), used)) int __v_scalar_driver(struct request *request) {
  word a = nested_lookup_small(request->input[0] % 3, request->input[1] & 3, request->input[2]);
  word b = nested_lookup_large(request->input[3] & 31, request->input[4] & 3, request->input[2]);
  word c = nested_row_first(request->input[0] & 31, request->input[1]);
  request->input[3] = a;
  request->input[4] = b;
  request->result = a + 17*b + 31*c;
  return 0;
}
#elif defined(NARROW_ARGUMENT_TABLES)
static const word argument_table[256] = {
  15395015496443279235UL, 5445252989485370262UL, 16845967800252387241UL, 1080996038342198204UL,
  12500853346511046615UL, 14029686561584897002UL, 6983622182922117117UL, 9665359310387663632UL,
  2602474534190798635UL, 6509199556356139838UL, 18126095945325768529UL, 1856661720275215204UL,
  13780911191832356735UL, 15958289141530819218UL, 8263750328305876645UL, 10441090894537945784UL,
  3950095101292017363UL, 6055371545135581926UL, 14573817778724015865UL, 7761986682934886924UL,
  9940455356686861863UL, 3398785262921095738UL, 5576125906524839501UL, 16383526642369401440UL,
  42076544626660987UL, 12019252099077679502UL, 14124495497443028385UL, 8826988849956233652UL,
  11220513202037532111UL, 4174519114809915874UL, 6856262847963872757UL, 18235541571416600840UL,
  1389679519248233763UL, 12718347791223179574UL, 15490200900517416265UL, 8373231138726756700UL,
  16891607003604698487UL, 838376278244546698UL, 12221085555280895133UL, 14976050157185552560UL,
  7857956703063626955UL, 9458803531710425310UL, 2359865769205624049UL, 5113669355487387652UL,
  16442359557565441055UL, 1902331709961369650UL, 13281619237249547333UL, 15675143580778655832UL,
  9205577269095298163UL, 11328903295858341766UL, 3707539180519066521UL, 5812786968340467628UL,
  17789971327466308551UL, 1502555620569057242UL, 9950061432619178989UL, 2904034360080604928UL,
  5297558712199254811UL, 17292713481018480430UL, 952371690992741185UL, 11776658794900631380UL,
  13881943974707962735UL, 7394369853061932674UL, 9568301941875325589UL, 4179588537055067816UL,
  6374980893848482499UL, 17993003242787387094UL, 2300060496236202729UL, 13628682520003137276UL,
  15211541347214967319UL, 8166675358950737450UL, 10848430155940977213UL, 3802400884337073744UL,
  12266724757592887915UL, 14445191223765358206UL, 7615369927245261201UL, 10369182309683359140UL,
  3305138648197783999UL, 4830543585944659410UL, 16231258396711680485UL, 484283441393630712UL,
  11885031237479592211UL, 15720824634300691750UL, 8674751390825384249UL, 11410540509903752524UL,
  4581820924098117991UL, 6759198873725011322UL, 17511386610747775117UL, 1259964516497792160UL,
  13166206186346254523UL, 15343557747757520078UL, 5343202313597954273UL, 16725896188042718452UL,
  1029542756460404751UL, 12646439136810345506UL, 14841796309164963893UL, 7147281676635651144UL,
  9325741554294075491UL, 2784080325341066358UL, 4943417496840517513UL, 18073516754884053916UL,
  1733210149201039287UL, 13710385703676822474UL, 16121878343737919453UL, 9076983768204794864UL,
  10605808195746193163UL, 3559805312425677598UL, 6295596639154722609UL, 17620885012348103492UL,
  7692516803449122655UL, 9815814174219199346UL, 3346272051829925509UL, 5740913499105229464UL,
  17141637105965137587UL, 277727730332758726UL, 11606376150934877913UL, 14361340752839510764UL,
  7243262691889024519UL, 11167999913573745178UL, 4049877940940801581UL, 6804798562312723008UL,
  18421723538584542811UL, 2134316627747279470UL, 12958570686143370625UL, 15060434245965785492UL,
  8608877934779215279UL, 10714198290636480962UL, 786999962172630485UL, 12115657170244155880UL,
  14851404516474797315UL, 7805375313665995030UL, 10200025565624382761UL, 2577568527103805756UL,
  4700868105482882391UL, 16677999679431033194UL, 337666754222114173UL, 13467774808395995280UL,
  15627138367298428075UL, 9085503457938297022UL, 11259431148696392913UL, 4447589126439692516UL,
  6048479944141008127UL, 17377172336622755858UL, 1685351091898836005UL, 13068016311193958456UL,
  3067634488718097491UL, 5246103222633033830UL, 17151254177013855353UL, 899858471248721804UL,
  12516710879723326375UL, 14118729787765198778UL, 7000642999432905677UL, 9736458506827827168UL,
  2690429243851742203UL, 6521681588867473166UL, 17940419594236465953UL, 2175421512800769844UL,
  13576162711775030095UL, 15970806358141087586UL, 8330310740679992181UL, 10507618321600456328UL,
  3965990017900165795UL, 6144485140060618422UL, 14608852993743794889UL, 7562832518304478940UL,
  10245671364972628727UL, 3199633297317776906UL, 4782536173508543005UL, 16399432553824798256UL,
  126651355279645259UL, 12049748529825537630UL, 14227082507845948017UL, 8838415351304836484UL,
  11016892821182998943UL, 4529309903377362354UL, 6634551102782235077UL, 17458802953565005272UL,
  1406735520126990835UL, 12825473585625529606UL, 15507221716763472153UL, 8461148464732337452UL,
  16908627819850729799UL, 621220916760350042UL, 12598429525309030765UL, 14703714705149265024UL,
  7095817399574435995UL, 9489332955599936686UL, 2443314679150055617UL, 5126221695535420628UL,
  16508913371829086447UL, 1968856945479592962UL, 13297514153589252117UL, 16052452375804257320UL,
  8952415093316892739UL, 10553290586537147478UL, 3723398912746238057UL, 5901876382591235196UL,
  17861037538532505495UL, 1519611630046137258UL, 10038013943264923581UL, 2934528600696996816UL,
  5688343113405450219UL, 17017000330067041278UL, 171164657659633425UL, 11554990969790321444UL,
  13948469202751346495UL, 7478909488201198418UL, 9585320559324786533UL, 4286716539070636920UL,
  6392001710359209619UL, 18369186138174651046UL, 2028817951250677433UL, 12835055412177203916UL,
  15012424565710943975UL, 8182568084882295546UL, 10951017166079593997UL, 3832897323951489568UL,
  12351299568518432315UL, 14456619932726696526UL, 7970160715804647009UL, 10147512285809775220UL,
  2452929552253457807UL, 4630263530005703074UL, 16266328796107713973UL, 573397044635410888UL,
  11902054252741010915UL, 15809861271724341750UL, 8745815401790913801UL, 11427596518307049756UL,
  4381576042867078455UL, 5925039368178911562UL, 17325710258609966429UL, 1272481740892881264UL,
  13249666091403363467UL, 15410153352061278366UL, 5409762724940340401UL, 16810433555174609092UL,
  1045435473768010975UL, 12465301578268961010UL, 13994161181588057093UL, 6948123122556690456UL,
  9341601286530196531UL, 2855144345973848134UL, 5032495907385113689UL, 18090570565328924780UL,
  1821162659871781767UL, 13740882143291799450UL, 15918233773359074221UL, 8223683965051932608UL,
  10384173416105804763UL, 3914596109574473710UL, 6308076472638610177UL, 17708802278492020500UL,
  7727552018473063215UL, 9904921180664371010UL, 3363295067325705045UL, 5540600457809047400UL
};
__attribute__((noinline)) word byte_index(unsigned char index) {
  return argument_table[index];
}
__attribute__((noinline)) word signed_value(signed char index) {
  return (word)(long)index ^ 0x13ea478692bc51dfUL;
}
__attribute__((noinline)) word half_index(unsigned short index) {
  return argument_table[index >> 8] ^ index;
}
struct request { word input[5], result; };
__attribute__((section("syscall"), used)) int __v_scalar_driver(struct request *request) {
  word a = byte_index(request->input[0] ^ request->input[3]);
  word b = signed_value(request->input[1]);
  word c = half_index(request->input[2]);
  request->input[3] = a;
  request->input[4] = b;
  request->result = a + 17*b + 31*c;
  return 0;
}
#elif defined(PACKED_INTEGER_TABLES)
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
