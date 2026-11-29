/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SOURCE_INITIALIZERS_H
#define RT_SOURCE_INITIALIZERS_H
#include "btf_slots.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <libelf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* Ordinary data relocations are not processed by libbpf. Resolve a compiled
 * function through the same func_info/JIT array pairing used by entry binding.
 * Prefer its own exported root over a copy in another root's private graph. */
static inline uint64_t rt_source_function_address(struct bpf_object *object,
                                                 const char *name)
{
 struct bpf_program *program;
 for (unsigned pass = 0; pass < 2; ++pass) {
  bpf_object__for_each_program(program, object) {
   int fd = bpf_program__fd(program);
   if (fd < 0 || (pass == 0) != !strcmp(name, bpf_program__name(program))) continue;
   struct rt_bpf_jit_location location;
   if (!rt_bpf_jit_metadata(fd, name, &location) &&
       (!pass || (location.identity && !strcmp(location.identity,"btf_function"))))
    return location.address;
  }
 }
 return 0;
}

/* Populate only the loaded object's own data maps, once, before publication.
 * A short ordinary BPF program supplies map-value addresses in the kernel;
 * no address lookup, initialization guard or added call runs on a method path.
 * Function/data relocations keep their ELF addends. Other relocation classes
 * retain their existing loader handling. */
static inline int rt_source_initializers(struct bpf_object *object,
                                         const void *bytes, size_t size)
{
 if (elf_version(EV_CURRENT) == EV_NONE) return -ELIBBAD;
 Elf *elf = elf_memory((char *)bytes, size);
 if (!elf) return -EINVAL;
 struct bpf_insn *code = NULL;size_t count = 0;
 size_t names;int error = elf_getshdrstrndx(elf, &names) ? -EINVAL : 0;
 Elf_Scn *section = NULL;
 while (!error && (section = elf_nextscn(elf, section))) {
  GElf_Shdr header;
  if (!gelf_getshdr(section, &header)) {error = -EINVAL;break;}
  if (header.sh_type != SHT_REL && header.sh_type != SHT_RELA) continue;
  Elf_Scn *destination = elf_getscn(elf, header.sh_info);
  GElf_Shdr destination_header;
  if (!destination || !gelf_getshdr(destination, &destination_header)) continue;
  const char *name = elf_strptr(elf, names, destination_header.sh_name);
  struct bpf_map *target = name ? bpf_object__find_map_by_name(object, name) : NULL;
  if (!target || !bpf_map__is_internal(target)) continue;
  Elf_Data *data = elf_getdata(destination, NULL), *relocations = elf_getdata(section, NULL);
  Elf_Scn *symbols_section = elf_getscn(elf, header.sh_link);GElf_Shdr symbols_header;
  if (!data || !relocations || !symbols_section || !gelf_getshdr(symbols_section, &symbols_header)) continue;
  Elf_Data *symbols = elf_getdata(symbols_section, NULL);
  for (size_t i = 0; header.sh_entsize && i < header.sh_size / header.sh_entsize; ++i) {
   GElf_Rel rel;GElf_Rela rela;uint64_t offset, binding;int64_t addend;
   if (header.sh_type == SHT_RELA) {
    if (!gelf_getrela(relocations, i, &rela)) continue;
    offset = rela.r_offset;binding = rela.r_info;addend = rela.r_addend;
   } else {
    if (!gelf_getrel(relocations, i, &rel)) continue;
    offset = rel.r_offset;binding = rel.r_info;
    if (offset > data->d_size || data->d_size - offset < sizeof(addend)) continue;
    memcpy(&addend, (char *)data->d_buf + offset, sizeof(addend));
   }
   if (GELF_R_TYPE(binding) != 2) continue; /* R_BPF_64_ABS64 */
   GElf_Sym symbol;
   if (!gelf_getsym(symbols, GELF_R_SYM(binding), &symbol) || symbol.st_shndx == SHN_UNDEF) continue;
   Elf_Scn *owner = elf_getscn(elf, symbol.st_shndx);GElf_Shdr owner_header;
   if (!owner || !gelf_getshdr(owner, &owner_header)) continue;
   const char *owner_name = elf_strptr(elf, names, owner_header.sh_name);
   struct bpf_map *source = owner_name ? bpf_object__find_map_by_name(object, owner_name) : NULL;
   uint64_t value = 0;
   if (!source) {
    GElf_Sym function_symbol = symbol;int64_t function_addend = addend;
    /* Private functions use a section-symbol relocation plus the function's
     * offset. Resolve that ordinary ELF spelling before selecting its JIT
     * function; the section itself has no callable BTF identity. */
    if (GELF_ST_TYPE(symbol.st_info) == STT_SECTION) {
     for (size_t n = 0; symbols_header.sh_entsize && n < symbols_header.sh_size / symbols_header.sh_entsize; ++n) {
      GElf_Sym candidate;
      if (gelf_getsym(symbols, n, &candidate) && GELF_ST_TYPE(candidate.st_info) == STT_FUNC &&
          candidate.st_shndx == symbol.st_shndx && candidate.st_value == symbol.st_value + addend) {
       function_symbol = candidate;function_addend = 0;break;
      }
     }
    }
    const char *function = elf_strptr(elf, symbols_header.sh_link, function_symbol.st_name);
    if (GELF_ST_TYPE(function_symbol.st_info) != STT_FUNC || !function) continue;
    value = rt_source_function_address(object, function);
    if (!value) continue;
    value += function_addend;
   }
   struct bpf_insn *grown = realloc(code, (count + 10) * sizeof(*code));
   if (!grown) {error = -ENOMEM;break;}code = grown;
   code[count++] = (struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,
    .dst_reg=BPF_REG_1,.src_reg=BPF_PSEUDO_MAP_VALUE,.imm=bpf_map__fd(target)};
   code[count++] = (struct bpf_insn){.imm=offset};
   code[count++] = (struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,
    .src_reg=source ? BPF_PSEUDO_MAP_VALUE : 0,
    .imm=source ? bpf_map__fd(source) : (uint32_t)value};
   code[count++] = (struct bpf_insn){.imm=source ? 0 : value >> 32};
   uint64_t displacement = symbol.st_value + addend;
   if (source && displacement) {
    code[count++] = (struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_3,.imm=(uint32_t)displacement};
    code[count++] = (struct bpf_insn){.imm=displacement >> 32};
    code[count++] = (struct bpf_insn){.code=BPF_ALU64|BPF_ADD|BPF_X,.dst_reg=BPF_REG_2,.src_reg=BPF_REG_3};
   }
   code[count++] = (struct bpf_insn){.code=BPF_STX|BPF_MEM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_REG_2};
  }
 }
 elf_end(elf);
 if (!error && count) {
  code[count++] = (struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0};
  code[count++] = (struct bpf_insn){.code=BPF_JMP|BPF_EXIT};
  uint32_t frame = 0;char log[4096] = {};
  LIBBPF_OPTS(bpf_prog_load_opts, options,
   .prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL,
   .log_level=4,.log_buf=log,.log_size=sizeof(log),
   .trusted_stack_sizes=&frame,.trusted_stack_size_cnt=1);
  int fd = bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"source_init","GPL",code,count,&options);
  if (fd < 0) {
   error = -errno;
   fprintf(stderr,"Source initializer load error=%d: %s\n",error,log);
  }
  else {
   LIBBPF_OPTS(bpf_test_run_opts, run);
   if (bpf_prog_test_run_opts(fd, &run)) error = -errno;
   close(fd);
  }
 }
 free(code);return error;
}
#endif
