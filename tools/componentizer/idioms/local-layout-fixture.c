// SPDX-License-Identifier: GPL-2.0-only
struct alpha {unsigned int value;long count;};
struct beta {unsigned int value;long count;};
struct nested {struct alpha payload;unsigned long tag;};
struct qualified {const unsigned int value;long count;};
struct linked {struct linked *next;unsigned long count;};
struct bits {unsigned int value:3;};
enum mode {first=0,second=1};
struct enumerated {enum mode mode;};
struct matrix {unsigned long grid[2][3];};
union choice {unsigned long value;long signed_value;};
#define KEEP(type,name) type name __attribute__((used));
KEEP(struct alpha,alpha_global)
KEEP(struct beta,beta_global)
KEEP(struct nested,nested_global)
KEEP(struct qualified,qualified_global)
KEEP(struct linked,linked_global)
KEEP(struct bits,bits_global)
KEEP(struct enumerated,enumerated_global)
KEEP(struct matrix,matrix_global)
KEEP(union choice,choice_global)
extern void consume(void *);
void local_alpha(void) {struct alpha item={1,2};consume(&item);}
void local_beta(void) {struct beta item={1,2};consume(&item);}
void local_nested(void) {struct nested item={{1,2},3};consume(&item);}
void local_qualified(void) {struct qualified item={1,2};consume(&item);}
void local_linked(void) {struct linked item={0,2};consume(&item);}
void local_bits(void) {struct bits item={1};consume(&item);}
void local_enum(void) {struct enumerated item={first};consume(&item);}
void local_matrix(void) {struct matrix item={0};consume(&item);}
void local_union(void) {union choice item={.value=1};consume(&item);}
void local_array(void) {struct alpha items[2]={{1,2},{3,4}};consume(items);}
void pointer_only(struct alpha *item) {consume(item);}
long scalarized(long n) {struct alpha item={7,n};return item.count+item.value;}
