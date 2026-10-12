// SPDX-License-Identifier: GPL-2.0-only
// Same original source body; separate Linux/native-GS and L1/BPF guests.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <sched.h>
#ifdef NATIVE_ORACLE
#include <sys/syscall.h>
#include <unistd.h>
#include <asm/prctl.h>
extern "C" unsigned store_test(void *);
extern "C" char ebpfos_percpu_store_sample[],this_cpu_off[];
#else
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#include "../../tools/componentizer/idioms/field_authority.h"
struct FieldLoad { const btf *types=nullptr;ebpfos_field_authority *authority=nullptr; };
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
  auto *fields=reinterpret_cast<FieldLoad *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
  int rc=ebpfos_field_authority_prepare(fields->types,opts,fields->authority);
  fprintf(stderr,"AUTHORITY rc=%d fields=%u functions=%u\n",rc,opts->ebpfos_field_access_cnt,opts->func_info_cnt);
  for(unsigned n=0;n<opts->ebpfos_field_access_cnt;++n) {auto f=opts->ebpfos_field_accesses[n];fprintf(stderr,"FIELD type=%u offset=%u size=%u owner=%u\n",f.btf_id,f.offset,f.size,f.func_info_idx);}
  return rc;
}
#endif
int main(int argc,char **argv) {
  unsigned key=0,errors=0;
#ifdef NATIVE_ORACLE
#ifndef LOCKED_BITS_CONTROL
  uintptr_t start=std::min(uintptr_t(ebpfos_percpu_store_sample),uintptr_t(this_cpu_off));
  uintptr_t end=std::max(uintptr_t(ebpfos_percpu_store_sample)+32,uintptr_t(this_cpu_off)+8);
  auto *shadow=static_cast<unsigned char *>(calloc(1,end-start));
  if(!shadow)return 2;
  uintptr_t delta=uintptr_t(shadow)-start;
  memcpy(shadow+uintptr_t(this_cpu_off)-start,&delta,8);
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,delta))return 3;
#endif
#else
  if(argc!=3)return 2;
  FieldLoad fields;
  if(ebpfos_field_authority_open(argv[2],&fields.authority))return 3;
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_opts,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
  int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_opts);
  if(handler<0)return 3;
  std::vector<char> log(8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file(argv[1],&opts);
  if(!object||libbpf_get_error(object))return 4;
  fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);
  std::ofstream("/output/source.verifier")<<log.data();
  if(rc||bpf_object__btf_fd(object)<0)return 5;
  auto *program=bpf_object__find_program_by_name(object,"__wk_load_test");
  if(!program||bpf_object__next_map(object,nullptr))return 6;
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)||!info.jited_prog_len)return 7;
  std::vector<bpf_func_info> functions(info.nr_func_info);
  std::vector<char> machine(info.jited_prog_len);
  info={};info.nr_func_info=functions.size();info.func_info=(uintptr_t)functions.data();
  info.func_info_rec_size=sizeof(bpf_func_info);info.jited_prog_len=machine.size();info.jited_prog_insns=(uintptr_t)machine.data();
  if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 7;
  bool independent=false;
  for(auto &function:functions) {
    auto *t=btf__type_by_id(fields.types,function.type_id);
    if(t&&btf_is_func(t)&&btf_vlen(t)==BTF_FUNC_GLOBAL&&
       (!strcmp(btf__name_by_offset(fields.types,t->name_off),"store_test")||
        !strcmp(btf__name_by_offset(fields.types,t->name_off),"__wk_btf_73746f72655f74657374")))independent=true;
  }
  if(!independent)return 8;
  std::ofstream jit("/output/source.jit",std::ios::binary);jit.write(machine.data(),machine.size());jit.close();
#endif
  puts("cpu,case,return,errors,object_bytes");
  for(unsigned cpu=0;cpu<4;++cpu) {
    cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
    if(sched_setaffinity(0,sizeof(mask),&mask))return 9;
    for(unsigned n=0;n<256;++n) {
      alignas(8) unsigned char io[64];
      for(unsigned j=0;j<64;++j)io[j]=static_cast<unsigned char>(j*17+n*13+cpu*19);
#ifdef INDEXED_ARITHMETIC_CONTROL
      uint64_t indexedBefore,indexedFull;
      memcpy(&indexedBefore,io,8);indexedBefore=(indexedBefore&~7ULL)|(n&1);
      if((n&31)<3) {
        indexedBefore=(n&31)==1 ? 1 : 0;
        indexedFull=(n&31)==0 ? 0 : (n&31)==1 ? ~0ULL : 0x8000000000000000ULL;
        memcpy(io+16,&indexedFull,8);
      }
      memcpy(io,&indexedBefore,8);
#endif
#ifdef FINITE_CHOICE_CONTROL
      if((n&31)<3) {
        uint64_t before=(n&31)==0 ? 0 : (n&31)==1 ? 1 : 3;
        uint64_t full=(n&31)==2 ? ~0ULL : 0,after=~0ULL;
        memcpy(io,&before,8);memcpy(io+16,&full,8);memcpy(io+24,&after,8);
      }
#endif
#if defined(ARITHMETIC_CONTROL) || defined(LOGICAL_CONTROL) || defined(XADD_CONTROL) || defined(GS_COMPARE_CONTROL)
      if((n&15)<3) {
        uint64_t full=(n&15)==0 ? 0 : (n&15)==1 ? 0x7fffffffffffffffULL : ~0ULL;
        uint64_t before=(n&15)==0 ? 1 : full;
        uint32_t word=(n&15)==0 ? 0xfffffffeU : (n&15)==1 ? 0x80000000U : ~0U;
        memcpy(io,&before,8);memcpy(io+12,&word,4);memcpy(io+16,&full,8);
#if defined(NARROW_XADD_CONTROL) || defined(GS_COMPARE_CONTROL)
        io[8]=(n&15)==0 ? 255 : (n&15)==1 ? 128 : 0;
        uint16_t half=(n&15)==0 ? 65535 : (n&15)==1 ? 32768 : 0;
        memcpy(io+10,&half,2);
#endif
      }
#endif
      unsigned answer=0;
#ifdef NATIVE_ORACLE
      answer=store_test(io);
#else
      alignas(8) unsigned char frame[304]={};memcpy(frame+40,io,64);
      LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
      errors+=bpf_prog_test_run_opts(bpf_program__fd(program),&run)!=0;answer=run.retval;
      memcpy(io,frame+176,64);
#endif
      unsigned char expected[32];memcpy(expected,io,32);
#ifdef INDEXED_ARITHMETIC_CONTROL
      uint64_t before,full;memcpy(&before,io,8);memcpy(&full,io+16,8);
      bool updated=!(before&7);
      if(updated)full+=before^full;
      memcpy(expected+16,&full,8);
      unsigned expectedAnswer=static_cast<unsigned>(full)^(updated&&full==0);
#elif defined(INDEXED_STORE_CONTROL)
      uint64_t before,full;memcpy(&before,io,8);memcpy(&full,io+16,8);
      if(!(before&7)) {
        uint64_t value=before^full;
#ifdef INDEXED_IMMEDIATE_CONTROL
        value=~0ULL;
#endif
        uint16_t h=value;uint32_t w=value;expected[8]=uint8_t(value);
        memcpy(expected+10,&h,2);memcpy(expected+12,&w,4);memcpy(expected+16,&value,8);
      }
      uint16_t h;uint32_t w;memcpy(&h,expected+10,2);memcpy(&w,expected+12,4);
      unsigned expectedAnswer=expected[8]+h+w;
#elif defined(GS_COMPARE_CONTROL)
      uint64_t before,full,after;uint32_t word;uint16_t half;
      memcpy(&before,io,8);memcpy(&full,io+16,8);memcpy(&after,io+24,8);
      memcpy(&word,io+12,4);memcpy(&half,io+10,2);
      unsigned expectedAnswer=io[8]^(unsigned(half)<<16)^word^unsigned(full)^unsigned(full>>32);
      bool success=!(after&1);expectedAnswer^=success?15:0;
      if(success) {
        uint64_t desired=before^full;uint16_t h=desired;uint32_t w=desired;
        expected[8]=uint8_t(desired);memcpy(expected+10,&h,2);
        memcpy(expected+12,&w,4);memcpy(expected+16,&desired,8);
      }
#elif defined(FINITE_CHOICE_CONTROL)
      uint64_t before,full,value;
      memcpy(&before,io,8);memcpy(&full,io+16,8);
      unsigned index=before&1 ? (before&2 ? 2 : 3) : 0;
      memcpy(&value,expected+8*index,8);value+=before^full;
      memcpy(expected+8*index,&value,8);
      memcpy(&full,expected+16,8);
      unsigned expectedAnswer=static_cast<unsigned>(full)^(value==0);
#elif defined(XADD_CONTROL)
      uint64_t before,full;uint32_t word;
      memcpy(&before,io,8);memcpy(&full,io+16,8);memcpy(&word,io+12,4);
      uint64_t amount=before^full;
      unsigned expectedAnswer=word^unsigned(full)^unsigned(full>>32);
#ifdef NARROW_XADD_CONTROL
      uint16_t half;memcpy(&half,io+10,2);
      expectedAnswer^=io[8]^(unsigned(half)<<16);
      expected[8]=uint8_t(io[8]+amount);half+=uint16_t(amount);
      memcpy(expected+10,&half,2);
#endif
      word+=static_cast<uint32_t>(amount);full+=amount;
      memcpy(expected+12,&word,4);memcpy(expected+16,&full,8);
#elif defined(NARROW_ATOMIC_BITS_CONTROL)
      uint64_t set,clear,toggle;uint16_t half;
      memcpy(&set,io,8);memcpy(&clear,io+16,8);memcpy(&toggle,io+24,8);
      expected[8]=uint8_t((expected[8]|uint8_t(set))&uint8_t(clear))^uint8_t(toggle);
      memcpy(&half,io+10,2);
      half=uint16_t((half|uint16_t(set))&uint16_t(clear))^uint16_t(toggle);
      memcpy(expected+10,&half,2);
      uint32_t word;memcpy(&word,io+12,4);
      unsigned expectedAnswer=expected[8]+half+word;
#elif defined(LOCKED_BITS_CONTROL)
      expected[8]=(expected[8]|8)&~16;
      uint64_t set,clear;uint16_t half;
      memcpy(&set,io,8);set^=0x55;memcpy(&clear,io+16,8);memcpy(&half,io+10,2);
      half=(half|static_cast<uint16_t>(set))&static_cast<uint16_t>(clear);
      memcpy(expected+10,&half,2);
      uint32_t word;memcpy(&word,io+12,4);
      unsigned expectedAnswer=expected[8]+half+word;
#elif defined(READ_CHOICE_CONTROL)
      uint64_t before,full;memcpy(&before,io,8);memcpy(&full,io+16,8);
      full=before&1 ? full : before;
      memcpy(expected+16,&full,8);
      unsigned expectedAnswer=static_cast<unsigned>(full);
#elif defined(AREA_CONTROL)
      uint32_t word;uint16_t half;memcpy(&word,io+12,4);memcpy(&half,io+10,2);
      word+=1;memcpy(expected+12,&word,4);
      unsigned expectedAnswer=io[8]+half+word;
#elif defined(LOGICAL_CONTROL)
      uint64_t before,full;uint32_t word;
      memcpy(&before,io,8);memcpy(&full,io+16,8);memcpy(&word,io+12,4);
      uint64_t amount=before^full;
      uint8_t byte=(uint8_t)((io[8]|uint8_t(amount))&0x80)^uint8_t(amount);
      uint16_t half;memcpy(&half,io+10,2);
      half=((half|uint16_t(amount))&0x8000)^uint16_t(amount);
      expected[8]=byte;memcpy(expected+10,&half,2);
      word=((word|static_cast<uint32_t>(amount))&0x80000000U)^static_cast<uint32_t>(amount);
      full=((full|amount)&0xffffffff80000000ULL)^amount;
      memcpy(expected+12,&word,4);memcpy(expected+16,&full,8);
      unsigned expectedAnswer=word^((word==0)|(unsigned(int64_t(full)<0)<<1)|
                                   (unsigned(byte==0)<<2)|(unsigned(int16_t(half)<0)<<3));
#elif defined(ARITHMETIC_CONTROL)
      uint64_t before,full;uint32_t word;
      memcpy(&before,io,8);memcpy(&full,io+16,8);memcpy(&word,io+12,4);
      uint64_t amount=before^full;
      word+=static_cast<uint32_t>(amount)+1;full+=amount+1;
      memcpy(expected+12,&word,4);memcpy(expected+16,&full,8);
      unsigned expectedAnswer=word^((word==0)|(unsigned(int64_t(full)<0)<<1));
#elif defined(REGISTER_STORE_CONTROL)
      uint64_t full;memcpy(&full,io,8);full^=0x55;
      expected[8]=static_cast<unsigned char>(full);
      uint16_t half=full;uint32_t word=full;
      memcpy(expected+10,&half,2);memcpy(expected+12,&word,4);memcpy(expected+16,&full,8);
      unsigned expectedAnswer=static_cast<unsigned char>(full)+half+word;
#else
      expected[8]=255;expected[10]=255;expected[11]=255;
      memset(expected+12,255,4);
      uint64_t full=0xffffffff80000000ULL;memcpy(expected+16,&full,8);
      unsigned expectedAnswer=65789;
#endif
      errors+=memcmp(expected,io+32,32)!=0;errors+=answer!=expectedAnswer;
      printf("%u,%u,%u,%u,",cpu,n,answer,errors);
      for(unsigned char byte:io)printf("%02x",byte);putchar('\n');
    }
  }
#ifndef NATIVE_ORACLE
  bpf_object__close(object);libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(fields.authority);
#endif
  return errors?10:0;
}
