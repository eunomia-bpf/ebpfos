// SPDX-License-Identifier: GPL-2.0-only
// Report the actual record types emitted in each ELF object.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 std::ofstream functions(argv[2]);functions<<"function,linkage,arguments\n";
 auto *types=btf__parse_elf(argv[1],nullptr);if(libbpf_get_error(types))return 3;
 puts("function,argument,record_bytes,field,byte_offset,storage_bits,integer_bits");
 for(unsigned id=1;id<btf__type_cnt(types);id++) {
  auto *function=btf__type_by_id(types,id);if(!btf_is_func(function))continue;
  auto *prototype=btf__type_by_id(types,function->type);if(!prototype || !btf_is_func_proto(prototype))continue;
  functions<<btf__name_by_offset(types,function->name_off)<<','<<btf_vlen(function)<<','<<btf_vlen(prototype)<<'\n';
  for(unsigned arg=0;arg<btf_vlen(prototype);arg++) {
  auto *argument=btf__type_by_id(types,btf__resolve_type(types,btf_params(prototype)[arg].type));if(!argument || !btf_is_ptr(argument))continue;
  auto *record=btf__type_by_id(types,btf__resolve_type(types,argument->type));if(!record || !btf_is_struct(record))continue;
  auto *members=btf_members(record);
  for(unsigned member=0;member<btf_vlen(record);member++) {
   auto *field=btf__type_by_id(types,btf__resolve_type(types,members[member].type));if(!field || !btf_is_int(field))return 4;
   printf("%s,%u,%u,%s,%u,%u,%u\n",btf__name_by_offset(types,function->name_off),arg+1,record->size,btf__name_by_offset(types,members[member].name_off),btf_member_bit_offset(record,member)/8,field->size*8,btf_int_bits(field));
  }
  }
 }
 btf__free(types);return 0;
}
