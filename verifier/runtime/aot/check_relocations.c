// SPDX-License-Identifier: GPL-2.0-only
/* Exercise symbolic-ID operands and reject a changed symbolic value in KVM. */
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include "../../../runtime/aot/export.h"

extern unsigned long aot_smoke(unsigned long x);
extern unsigned long aot_branch(unsigned long x);
extern unsigned long aot_frame(unsigned long x);

static int live_result(int fd, uint32_t expected, bool packet_input)
{
	unsigned char packet[64] = {};
	struct bpf_test_run_opts run = { .sz = sizeof(run), .data_in = packet_input ? packet : NULL,
		.data_size_in = packet_input ? sizeof(packet) : 0 };

	return !bpf_prog_test_run_opts(fd, &run) && run.retval == expected;
}

/* Singleton address/call operands need stock subprogram fixups. Ordinary
 * verification must reject the cycles before the explicit source-trusted retry. */
static int self_reference_export(bool recursive)
{
 struct btf *types = btf__new_empty();
 struct bpf_func_info function = {};
 struct bpf_insn address_body[] = {
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_PSEUDO_FUNC,.imm=-1}, {},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=7},
  {.code=BPF_JMP|BPF_EXIT},
 };
 struct bpf_insn call_body[] = {
  {.code=BPF_JMP|BPF_JEQ|BPF_K,.dst_reg=BPF_REG_1,.off=2},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_1},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_CALL,.imm=-3},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=7},
  {.code=BPF_JMP|BPF_EXIT},
 };
 const struct bpf_insn *body = recursive ? call_body : address_body;
 size_t count = recursive ? sizeof(call_body)/sizeof(call_body[0]) : sizeof(address_body)/sizeof(address_body[0]);
 const char *name = recursive ? "self_call" : "self_reference";
 const char *label = recursive ? "self-call" : "self-reference";
 char path[128];
 char log[65536] = {};
 struct bpf_prog_load_opts options = {.sz=sizeof(options),
  .func_info=&function,.func_info_cnt=1,.func_info_rec_size=sizeof(function),
  .log_buf=log,.log_size=sizeof(log),.log_level=1};
 __u32 stack_size = 0;
 int value, prototype, fd, result = 1;
 FILE *records;
 if (libbpf_get_error(types)) return 1;
 value = btf__add_int(types,"int",4,BTF_INT_SIGNED);
 prototype = value > 0 ? btf__add_func_proto(types,value) : -1;
 function.type_id = prototype > 0 ? btf__add_func(types,name,BTF_FUNC_STATIC,prototype) : 0;
 if (!function.type_id || (int)function.type_id < 0 || btf__load_into_kernel(types)) goto out;
 options.prog_btf_fd = btf__fd(types);
 fd = bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,name,"GPL",body,count,&options);
 /* A function-address cycle retains the stock normal-verifier rejection.
  * Source-trusted export must still resolve the address through the JIT. */
 snprintf(path,sizeof(path),"/output/%s-normal.log",label);
 records = fopen(path,"w");
 if (records) {fprintf(records,"load_rc=%d\n%s",fd,log);fclose(records);}
 if (fd != (recursive ? -EINVAL : -E2BIG)) {if (fd >= 0) close(fd);goto out;}
 options.prog_flags = BPF_F_TRUSTED_KERNEL | BPF_F_EBPFOS_COMPONENT;
 options.trusted_stack_sizes = &stack_size;
 options.trusted_stack_size_cnt = 1;
 memset(log,0,sizeof(log));
 fd = bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,name,"GPL",body,count,&options);
 if (fd < 0) {fprintf(stderr,"%s load: %d\n%s",label,fd,log);goto out;}
 snprintf(path,sizeof(path),"/output/%s.csv",label);
 records = fopen(path,"w");
 if (records) {
  fprintf(records,"program,index,function,tier,error,file,bytes,jit_error\n");
  result = !recursive && !live_result(fd,7,true);
  if (!result) result = aot_export_fd(fd,label,"/output",records);
  if (!result) result = !live_result(fd,7,true);
  fclose(records);
 }
 close(fd);
out:
 btf__free(types);
 return result;
}

static int helper_inline_check(const char *path, int checks[3])
{
	/* Exercise the ordinary helper inlines before and after artifact export. */
	struct bpf_object *helper_object = bpf_object__open_file(path, NULL);
	if (libbpf_get_error(helper_object) || bpf_object__load(helper_object)) return 2;
	struct bpf_program *helper = bpf_object__find_program_by_name(helper_object, "helper_addresses");
	if (!helper) return 2;
	int helper_fd = bpf_program__fd(helper);
	/* kallsyms may choose a const alias for the same per-CPU allocation. */
	unsigned long task_address = 0, cpu_address = 0, value;
	char kind, name[512];
	FILE *symbols = fopen("/proc/kallsyms", "r");
	if (!symbols) return 2;
	while (fscanf(symbols, "%lx %c %511s", &value, &kind, name) == 3) {
		if (!strcmp(name, "current_task")) task_address = value;
		if (!strcmp(name, "cpu_number")) cpu_address = value;
	}
	rewind(symbols);
	FILE *aliases = fopen("/output/helper-aliases.csv", "w");
	if (!aliases) return 2;
	fprintf(aliases, "role,symbol\n");
	while (fscanf(symbols, "%lx %c %511s", &value, &kind, name) == 3) {
		if (value == task_address) fprintf(aliases, "current_task,%s\n", name);
		if (value == cpu_address) fprintf(aliases, "cpu_number,%s\n", name);
	}
	fclose(aliases);
	fclose(symbols);
	checks[0] = live_result(helper_fd, 0, false);
	FILE *helper_records = fopen("/output/helper-live.csv", "w");
	if (!helper_records) return 2;
	fprintf(helper_records, "program,index,function,tier,error,file,bytes,jit_error\n");
	checks[1] = !aot_export_fd(helper_fd, "helper-live", "/output", helper_records);
	fclose(helper_records);
	checks[2] = live_result(helper_fd, 0, false);
	bpf_object__close(helper_object);
	return checks[0] && checks[1] && checks[2] ? 0 : 1;
}

int main(int argc, char **argv)
{
	if (argc == 3 && !strcmp(argv[1], "--helpers")) {
		int checks[3] = {};
		int result = helper_inline_check(argv[2], checks);
		FILE *out = fopen("/output/helper-checks.csv", "w");
		if (!out) return 2;
		fprintf(out, "check,passed\nhelper_before_export,%d\nhelper_export,%d\nhelper_after_export,%d\n",
			checks[0], checks[1], checks[2]);
		fclose(out);
		return result;
	}

	struct btf *native;
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_aot_reloc operand = { .insn = 0, .type = 10 };
	struct bpf_aot_request request = { .nr_relocs = 1, .relocs = (uintptr_t)&operand };
	struct bpf_prog_info record = { .aot_request = (uintptr_t)&request };
	const struct bpf_insn *insns;
	struct bpf_insn *changed;
	FILE *file;
	int id, fd, err;
	void *data;
	uint32_t size;

	if (argc != 2) return 2;
	native = btf__load_vmlinux_btf();
	if (libbpf_get_error(native)) return 2;
	id = btf__find_by_name_kind(native, "__bpf_call_base", BTF_KIND_FUNC);
	if (id <= 0) return 2;
	object = bpf_object__open_file(argv[1], NULL);
	if (libbpf_get_error(object)) return 2;
	program = bpf_object__next_program(object, NULL);
	if (!program) return 2;
	insns = bpf_program__insns(program);
	size = bpf_program__insn_cnt(program) * sizeof(*insns);
	changed = malloc(size);
	if (!changed) return 2;
	memcpy(changed, insns, size);
	if (changed[0].code != (BPF_ALU64 | BPF_MOV | BPF_K) || changed[0].imm != 123)
		return 2;
	changed[0].imm = id;
	err = bpf_program__set_insns(program, changed, size / sizeof(*insns));
	free(changed);
	struct bpf_program *numeric = bpf_object__find_program_by_name(object, "numeric");
	struct bpf_program *global = bpf_object__find_program_by_name(object, "data_reference");
	unsigned long address = 0, global_address = 0;
	file = fopen("/proc/kallsyms", "r");
	if (!file || !numeric || !global) return 2;
	char symbol[512], kind;
	unsigned long candidate;
	while (fscanf(file, "%lx %c %511s", &candidate, &kind, symbol) == 3) {
		if (!strcmp(symbol, "__bpf_call_base")) address = candidate;
		if (!strcmp(symbol, "jiffies_64")) global_address = candidate;
	}
	fclose(file);
	if (!address || !global_address) return 2;
	insns = bpf_program__insns(numeric);
	size = bpf_program__insn_cnt(numeric) * sizeof(*insns);
	changed = malloc(size);
	if (!changed) return 2;
	memcpy(changed, insns, size);
	int replaced = 0;
	for (uint32_t i = 0; i + 1 < size / sizeof(*insns); i++) {
		if (changed[i].code != (BPF_LD | BPF_IMM | BPF_DW)) continue;
		uint64_t value = ((uint64_t)(uint32_t)changed[i+1].imm << 32) | (uint32_t)changed[i].imm;
		if (value != 0x7abc0123456789deUL) continue;
		changed[i].imm = address;
		changed[i+1].imm = address >> 32;
		replaced++;
	}
	if (replaced != 1 || bpf_program__set_insns(numeric, changed, size / sizeof(*insns))) return 2;
	free(changed);
	insns = bpf_program__insns(global);
	size = bpf_program__insn_cnt(global) * sizeof(*insns);
	changed = malloc(size);
	if (!changed) return 2;
	memcpy(changed, insns, size);
	/* This fixture's first operand is the scalar placeholder for the
	 * source's explicit native-data relocation description.
	 */
	if (changed[0].code != (BPF_LD | BPF_IMM | BPF_DW)) return 2;
	changed[0].imm = global_address;
	changed[1].imm = global_address >> 32;
	if (bpf_program__set_insns(global, changed, size / sizeof(*insns))) return 2;
	free(changed);
	if (err || bpf_object__load(object)) return 2;
	fd = bpf_program__fd(program);
	uint32_t expected = aot_smoke(id) + aot_branch(123) + aot_frame(123);
	int before = live_result(fd, expected, true);
	strcpy(operand.symbol, "__ebpfos_btf_id_func____bpf_call_base");
	if (aot_prog_info(fd, &record)) { perror("BTF ID export size"); return 1; }
	size = record.aot_size;
	data = malloc(size);
	if (!data) return 2;
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&request;
	record.aot_size = size;
	record.aot_elf = (uintptr_t)data;
	if (aot_prog_info(fd, &record)) { perror("BTF ID export"); return 1; }
	file = fopen("/output/btf-id.o", "wb");
	if (!file || fwrite(data, size, 1, file) != 1) return 2;
	fclose(file);free(data);
	struct bpf_aot_request numeric_request = {};
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&numeric_request;
	if (aot_prog_info(bpf_program__fd(numeric), &record)) return 1;
	size = record.aot_size; data = malloc(size);
	if (!data) return 2;
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&numeric_request;
	record.aot_size = size; record.aot_elf = (uintptr_t)data;
	if (aot_prog_info(bpf_program__fd(numeric), &record)) return 1;
	file = fopen("/output/numeric-address.o", "wb");
	if (!file || fwrite(data, size, 1, file) != 1) return 2;
	fclose(file);free(data);
	file = fopen("/output/numeric-value", "w");
	if (!file) return 2;
	fprintf(file, "%lu\n", address);fclose(file);
	struct bpf_aot_reloc global_operand = { .insn = 0, .type = 1 };
	strcpy(global_operand.symbol, "jiffies_64");
	struct bpf_aot_request global_request = {
		.nr_relocs = 1, .relocs = (uintptr_t)&global_operand,
	};
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&global_request;
	if (aot_prog_info(bpf_program__fd(global), &record)) return 1;
	size = record.aot_size; data = malloc(size);
	if (!data) return 2;
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&global_request;
	record.aot_size = size; record.aot_elf = (uintptr_t)data;
	if (aot_prog_info(bpf_program__fd(global), &record)) return 1;
	file = fopen("/output/native-data.o", "wb");
	if (!file || fwrite(data, size, 1, file) != 1) return 2;
	fclose(file);free(data);
	operand.type = 1;
	strcpy(operand.symbol, "__bpf_call_base");
	memset(&record, 0, sizeof(record));
	record.aot_request = (uintptr_t)&request;
	errno = 0;
	err = aot_prog_info(fd, &record);
	int refused = err == -1 && errno == EINVAL;
	file = fopen("/output/symbol-checks.csv", "w");
	if (!file) return 2;
	int after = live_result(fd, expected, true);
	fprintf(file, "check,passed\nbtf_id,1\nchanged_value,%d\nlive_before_export,%d\nlive_after_export,%d\n",
		refused, before, after);
	fclose(file);
	bpf_object__close(object);btf__free(native);
	return refused && before && after && !self_reference_export(false) && !self_reference_export(true) ? 0 : 1;
}
