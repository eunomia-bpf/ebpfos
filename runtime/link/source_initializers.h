/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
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

/* A component's cold program owns auxiliary Source storage allocated by the
 * ordinary NativeSequence section loader. Consumers use the same addresses.
 * Keep this owner until the component's callers and registered sites retire;
 * closing a consumer FD alone does not establish that retirement. */
struct rt_source_native_storage {
 struct bpf_object *owner;
 char *program;
 char **symbols;
 uint64_t *addresses;
 size_t count;
};

static inline void rt_source_native_close(struct rt_source_native_storage *storage)
{
 if (!storage) return;
 bpf_object__close(storage->owner);
 for (size_t i=0;i<storage->count;++i) free(storage->symbols[i]);
 free(storage->symbols);free(storage->addresses);free(storage->program);free(storage);
}

static inline void rt_source_native_symbols(struct rt_source_native_storage *storage,
                                            Elf *elf,Elf_Scn *table,char *payload)
{
 GElf_Shdr header;
 if(!gelf_getshdr(table,&header) || header.sh_type!=SHT_SYMTAB)return;
 Elf_Data *symbols=elf_getdata(table,NULL);if(!symbols)return;
 for(size_t i=0;header.sh_entsize && i<header.sh_size/header.sh_entsize;++i) {
  GElf_Sym symbol;
  if(!gelf_getsym(symbols,i,&symbol) ||
     (symbol.st_shndx!=SHN_UNDEF && symbol.st_shndx!=SHN_ABS))continue;
  const char *target=elf_strptr(elf,header.sh_link,symbol.st_name);
  for(size_t j=0;target && j<storage->count;++j)if(!strcmp(target,storage->symbols[j])) {
   symbol.st_shndx=SHN_ABS;symbol.st_value=storage->addresses[j];
   Elf64_Sym encoded={.st_name=symbol.st_name,.st_info=symbol.st_info,
    .st_other=symbol.st_other,.st_shndx=symbol.st_shndx,
    .st_value=symbol.st_value,.st_size=symbol.st_size};
   memcpy(payload+header.sh_offset+i*header.sh_entsize,&encoded,sizeof(encoded));
   break;
  }
 }
}

/* Bind undefined native ELF symbols to the component's own allocated data.
 * The normal JIT still decides whether each native record can be emitted.
 * Definitions, nonmatching externs and all instructions stay unchanged. */
static inline int rt_source_native_relocate(struct rt_source_native_storage *storage,
                                           void *bytes,size_t size)
{
 Elf *object=elf_memory(bytes,size);if(!object)return -EINVAL;
 size_t names;int error=elf_getshdrstrndx(object,&names)?-EINVAL:0;
 Elf_Scn *section=NULL;
 while(!error && (section=elf_nextscn(object,section))) {
  GElf_Shdr header;if(!gelf_getshdr(section,&header)){error=-EINVAL;break;}
  rt_source_native_symbols(storage,object,section,bytes);
  const char *name=elf_strptr(object,names,header.sh_name);
  if(!name || strcmp(name,".bpf.native"))continue;
  Elf_Data *data=elf_getdata(section,NULL);if(!data)continue;
  for(size_t at=0;at<data->d_size;) {
   uint32_t length,start,span;
   if(data->d_size-at<24){error=-EINVAL;break;}
   memcpy(&length,(char *)data->d_buf+at+4,4);
   memcpy(&start,(char *)data->d_buf+at+16,4);
   memcpy(&span,(char *)data->d_buf+at+20,4);
   if(!length || length>data->d_size-at || start>length || span>length-start){error=-EINVAL;break;}
   char *payload=(char *)bytes+header.sh_offset+at+start;
   Elf *native=elf_memory(payload,span);if(!native){error=-EINVAL;break;}
   Elf_Scn *table=NULL;
   while((table=elf_nextscn(native,table))) {
    rt_source_native_symbols(storage,native,table,payload);
   }
   elf_end(native);at+=length;
  }
 }
 elf_end(object);return error;
}

/* .BPF.native_exports is a NUL-separated cold program name followed by its
 * exported storage symbols. That program writes their addresses, in order,
 * to .data.native_addrs. This is allocation/linking metadata, not a run-path
 * lookup or an admission decision. The owner creates only this address map;
 * ordinary component maps keep their existing creation and loading path. */
static inline int rt_source_native_prepare(void *bytes,size_t size,
                                           struct rt_source_native_storage **out)
{
 *out=NULL;if(elf_version(EV_CURRENT)==EV_NONE)return -ELIBBAD;
 Elf *elf=elf_memory(bytes,size);if(!elf)return -EINVAL;
 size_t names;int error=elf_getshdrstrndx(elf,&names)?-EINVAL:0;
 Elf_Scn *section=NULL;struct rt_source_native_storage *storage=NULL;
 while(!error && (section=elf_nextscn(elf,section))) {
  GElf_Shdr header;if(!gelf_getshdr(section,&header)){error=-EINVAL;break;}
  const char *name=elf_strptr(elf,names,header.sh_name);
  if(!name || strcmp(name,".BPF.native_exports"))continue;
  Elf_Data *data=elf_getdata(section,NULL);if(!data || !data->d_size)continue;
  storage=calloc(1,sizeof(*storage));if(!storage){error=-ENOMEM;break;}
  const char *cursor=data->d_buf,*end=cursor+data->d_size;
  while(cursor<end && *cursor) {
   const char *next=memchr(cursor,0,end-cursor);if(!next){error=-EINVAL;break;}
   char *text=strndup(cursor,next-cursor);if(!text){error=-ENOMEM;break;}
   if(!storage->program)storage->program=text;
   else {
    char **grown=realloc(storage->symbols,(storage->count+1)*sizeof(*grown));
    if(!grown){free(text);error=-ENOMEM;break;}
    storage->symbols=grown;storage->symbols[storage->count++]=text;
   }
   cursor=next+1;
  }
  break;
 }
 elf_end(elf);
 if(error || !storage)goto done;
 /* Ordinary data initializers can also reference these exports. They do
  * not run in the allocation program. Resolve only their outer ELF extern
  * declarations to a placeholder before libbpf opens that program; native
  * records retain their actual definitions. Fill the real addresses below. */
 storage->addresses=calloc(storage->count?storage->count:1,sizeof(*storage->addresses));
 if(!storage->addresses){error=-ENOMEM;goto done;}
 elf=elf_memory(bytes,size);if(!elf){error=-EINVAL;goto done;}
 section=NULL;
 while((section=elf_nextscn(elf,section)))rt_source_native_symbols(storage,elf,section,bytes);
 elf_end(elf);
 storage->owner=bpf_object__open_mem(bytes,size,NULL);
 error=libbpf_get_error(storage->owner);
 if(error){storage->owner=NULL;goto done;}
 struct bpf_program *program,*init=NULL;
 bpf_object__for_each_program(program,storage->owner) {
  bool selected=!strcmp(bpf_program__name(program),storage->program);
  bpf_program__set_autoload(program,selected);
  if(selected) {
   init=program;
   bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL);
  }
 }
 if(!init){error=-ENOENT;goto done;}
 struct bpf_map *map,*addresses=bpf_object__find_map_by_name(storage->owner,".data.native_addrs");
 if(!addresses){error=-ENOENT;goto done;}
 bpf_object__for_each_map(map,storage->owner)bpf_map__set_autocreate(map,map==addresses);
 error=bpf_object__load(storage->owner);if(error)goto done;
 LIBBPF_OPTS(bpf_test_run_opts,run);
 error=bpf_prog_test_run_opts(bpf_program__fd(init),&run);if(error)goto done;
 if(run.retval){error=-(int)run.retval;goto done;}
 size_t amount=bpf_map__value_size(addresses);
 if(amount<storage->count*sizeof(*storage->addresses)){error=-EINVAL;goto done;}
 uint64_t *grown=realloc(storage->addresses,amount);
 if(!grown){error=-ENOMEM;goto done;}storage->addresses=grown;
 uint32_t key=0;
 if(bpf_map_lookup_elem(bpf_map__fd(addresses),&key,storage->addresses)){error=-errno;goto done;}
 error=rt_source_native_relocate(storage,bytes,size);
done:
 if(error)rt_source_native_close(storage);else *out=storage;
 return error;
}

static inline int rt_source_native_reuse(struct rt_source_native_storage *storage,
                                        struct bpf_object *object)
{
 if(!storage)return 0;
 struct bpf_program *init=bpf_object__find_program_by_name(object,storage->program);
 if(init)bpf_program__set_autoload(init,false);
 struct bpf_map *source=bpf_object__find_map_by_name(storage->owner,".data.native_addrs");
 struct bpf_map *map=bpf_object__find_map_by_name(object,".data.native_addrs");
 return map && source ? bpf_map__reuse_fd(map,bpf_map__fd(source)) : -ENOENT;
}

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

static inline int rt_source_initializer_run(struct bpf_insn *code,size_t count)
{
 if(!count)return 0;
 code[count++]=(struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0};
 code[count++]=(struct bpf_insn){.code=BPF_JMP|BPF_EXIT};
 uint32_t frame=0;char log[4096]={};
 LIBBPF_OPTS(bpf_prog_load_opts,options,
  .prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL,
  .log_level=4,.log_buf=log,.log_size=sizeof(log),
  .trusted_stack_sizes=&frame,.trusted_stack_size_cnt=1);
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"source_init","GPL",code,count,&options);
 if(fd<0) {
  int error=-errno;fprintf(stderr,"Source initializer load error=%d: %s\n",error,log);return error;
 }
 LIBBPF_OPTS(bpf_test_run_opts,run);
 int error=bpf_prog_test_run_opts(fd,&run)?-errno:0;close(fd);return error;
}

static inline uint64_t rt_source_native_address(const struct rt_source_native_storage *storage,
                                               const char *name)
{
 for(size_t i=0;storage && i<storage->count;++i)
  if(!strcmp(name,storage->symbols[i]))return storage->addresses[i];
 return 0;
}

/* Pointer initializers in native auxiliary storage are resolved after the
 * component's functions have JIT addresses. Static-call initialization uses
 * Linux's own update, so already registered direct sites receive the target
 * as well as the key field. This runs once, before component publication. */
static inline int rt_source_native_initializers(struct rt_source_native_storage *storage,
                                                struct bpf_object *object,
                                                const void *bytes,size_t size)
{
 if(!storage)return 0;
 Elf *elf=elf_memory((char *)bytes,size);if(!elf)return -EINVAL;
 size_t names;int error=elf_getshdrstrndx(elf,&names)?-EINVAL:0;
 struct bpf_insn *code=NULL;size_t count=0;struct btf *native=NULL;int update=0;
 Elf_Scn *section=NULL;
 while(!error && (section=elf_nextscn(elf,section))) {
  GElf_Shdr header;if(!gelf_getshdr(section,&header)){error=-EINVAL;break;}
  const char *name=elf_strptr(elf,names,header.sh_name);
  if(!name || strcmp(name,".BPF.native_initializers"))continue;
  Elf_Data *data=elf_getdata(section,NULL);if(!data)continue;
  const char *cursor=data->d_buf,*end=cursor+data->d_size;
  while(!error && cursor<end && *cursor) {
   const char *fields[5];
   for(unsigned i=0;i<5;++i) {
    const char *next=memchr(cursor,0,end-cursor);if(!next){error=-EINVAL;break;}
    fields[i]=cursor;cursor=next+1;
   }
   if(error)break;
   uint64_t destination=rt_source_native_address(storage,fields[0]);
   if(!destination){error=-ENOENT;break;}
   destination+=strtoull(fields[1],NULL,10);
   uint64_t value=rt_source_native_address(storage,fields[2]);
   if(!value)value=rt_source_function_address(object,fields[2]);
   if(!value){fprintf(stderr,"Source initializer unresolved symbol %s\n",fields[2]);error=-ENOENT;break;}
   value+=strtoll(fields[3],NULL,10);
   bool static_call=!strcmp(fields[4],"static_call");
   if(static_call && !update) {
    native=btf__load_vmlinux_btf();error=libbpf_get_error(native);
    if(error){native=NULL;break;}
    update=btf__find_by_name_kind(native,"__static_call_update",BTF_KIND_FUNC);
    if(update<0){error=update;break;}
   }
   struct bpf_insn *grown=realloc(code,(count+10)*sizeof(*code));
   if(!grown){error=-ENOMEM;break;}code=grown;
   code[count++]=(struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_1,.imm=(uint32_t)destination};
   code[count++]=(struct bpf_insn){.imm=destination>>32};
   unsigned reg=static_call?BPF_REG_3:BPF_REG_2;
   if(static_call)code[count++]=(struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_2};
   code[count++]=(struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=reg,.imm=(uint32_t)value};
   code[count++]=(struct bpf_insn){.imm=value>>32};
   code[count++]=static_call?
    (struct bpf_insn){.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=update}:
    (struct bpf_insn){.code=BPF_STX|BPF_MEM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_REG_2};
  }
 }
 elf_end(elf);btf__free(native);
 if(!error)error=rt_source_initializer_run(code,count);
 free(code);return error;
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
   bool absolute=symbol.st_shndx==SHN_ABS;
   Elf_Scn *owner = absolute ? NULL : elf_getscn(elf, symbol.st_shndx);GElf_Shdr owner_header;
   if (!absolute && (!owner || !gelf_getshdr(owner, &owner_header))) continue;
   const char *owner_name = absolute ? NULL : elf_strptr(elf, names, owner_header.sh_name);
   struct bpf_map *source = owner_name ? bpf_object__find_map_by_name(object, owner_name) : NULL;
   uint64_t value = absolute ? symbol.st_value+addend : 0;
   if (!source && !absolute) {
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
 if (!error) error=rt_source_initializer_run(code,count);
 free(code);return error;
}
#endif
