struct record { unsigned long value; };
static struct record private_record = { 7 };
static struct record private_cpu __attribute__((section(".data..percpu"))) = { 8 };
static struct record private_init __attribute__((section(".init.data"))) = { 9 };
static struct record private_exit __attribute__((section(".exit.data"))) = { 10 };
static const struct record private_const = { 11 };
static struct record private_ro_after __attribute__((section(".data..ro_after_init"))) = { 12 };
static struct record private_missing = { 13 };
static struct record *private_pointer = &private_record;
static struct record duplicate_record = { 14 };
static struct record wrong_extent = { 15 };
struct record public_record = { 16 }, global_but_btf_static = { 17 };
unsigned long consume(const volatile struct record *p) { return p->value; }
int main(void) { return consume(&private_record)+consume(&private_cpu)+consume(&private_init)+consume(&private_exit)+consume(&private_const)+consume(&private_ro_after)+consume(&private_missing)+consume(private_pointer)+consume(&duplicate_record)+consume(&wrong_extent)+consume(&public_record)+consume(&global_but_btf_static); }
