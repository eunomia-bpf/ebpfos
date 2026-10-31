// SPDX-License-Identifier: GPL-2.0-only
/* Exercise symbolic-ID operands and reject a changed symbolic value in KVM. */
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include "export.h"

extern unsigned long aot_smoke(unsigned long x);
extern unsigned long aot_branch(unsigned long x);
extern unsigned long aot_frame(unsigned long x);

static int live_result(int fd, uint32_t expected)
{
	unsigned char packet[64] = {};
	struct bpf_test_run_opts run = { .sz = sizeof(run), .data_in = packet,
		.data_size_in = sizeof(packet) };

	return !bpf_prog_test_run_opts(fd, &run) && run.retval == expected;
}

/* A singleton program still needs the stock subprogram address fixup. No
 * native context or trusted flag is supplied to this ordinary socket entry. */
static int self_reference_export(void)
{
 struct btf *types = btf__new_empty();
 struct bpf_func_info function = {};
 struct bpf_insn body[] = {
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_PSEUDO_FUNC,.imm=-1}, {},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=7},
  {.code=BPF_JMP|BPF_EXIT},
 };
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
 function.type_id = prototype > 0 ? btf__add_func(types,"self_reference",BTF_FUNC_STATIC,prototype) : 0;
 if (!function.type_id || (int)function.type_id < 0 || btf__load_into_kernel(types)) goto out;
 options.prog_btf_fd = btf__fd(types);
 fd = bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,"self_reference","GPL",body,
                    sizeof(body)/sizeof(body[0]),&options);
 /* A function-address cycle retains the stock normal-verifier rejection.
  * Source-trusted export must still resolve the address through the JIT. */
 records = fopen("/output/self-reference-normal.log","w");
 if (records) {fprintf(records,"load_rc=%d\n%s",fd,log);fclose(records);}
 if (fd != -E2BIG) {if (fd >= 0) close(fd);goto out;}
 options.prog_flags = BPF_F_TRUSTED_KERNEL | BPF_F_EBPFOS_COMPONENT;
 options.trusted_stack_sizes = &stack_size;
 options.trusted_stack_size_cnt = 1;
 memset(log,0,sizeof(log));
 fd = bpf_prog_load(BPF_PROG_TYPE_SOCKET_FILTER,"self_reference","GPL",body,
                    sizeof(body)/sizeof(body[0]),&options);
 if (fd < 0) {fprintf(stderr,"self-reference load: %d\n%s",fd,log);goto out;}
 records = fopen("/output/self-reference.csv","w");
 if (records) {
  fprintf(records,"program,index,function,tier,error,file,bytes,jit_error\n");
  result = !live_result(fd,7) || aot_export_fd(fd,"self-reference","/output",records);
  if (!result) result = !live_result(fd,7);
  fclose(records);
 }
 close(fd);
out:
 btf__free(types);
 return result;
}

int main(int argc, char **argv)
{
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
	int before = live_result(fd, expected);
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
	int after = live_result(fd, expected);
	fprintf(file, "check,passed\nbtf_id,1\nchanged_value,%d\nlive_before_export,%d\nlive_after_export,%d\n",
		refused, before, after);
	fclose(file);
	bpf_object__close(object);btf__free(native);
	return refused && before && after && !self_reference_export() ? 0 : 1;
}
