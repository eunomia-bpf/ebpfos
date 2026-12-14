// SPDX-License-Identifier: GPL-2.0-only
#include "bit_count_fixture.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <iterator>
#include <string>
#include <vector>
int main(int argc,char **argv)
{
 if(argc!=4 && argc!=6 && argc!=8)return 2;
 std::vector<unsigned long> boundaries;
 for(unsigned divisor : {7,19})
  for(unsigned long power=divisor;power<=~0U;power*=divisor)
   boundaries.insert(boundaries.end(),{power-1,power,power+1});
 puts("cpu,comparisons,errors,tier,static_fallbacks");
 for(unsigned arm=0;arm<unsigned(argc-2);++arm) {
  std::string label=(arm<2?"v":arm<4?"direct-v":"minsize-v")+std::to_string(3+arm%2);
  auto *object=bpf_object__open_file(argv[arm+1],nullptr);
  if(libbpf_get_error(object))return 3;
  auto *program=bpf_object__find_program_by_name(object,"bit_counts");
  if(!program)return 4;
  std::vector<char> log(8<<20);
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  int rc=bpf_object__load(object);
  auto *file=fopen((std::string(argv[argc-1])+"/"+label+".verifier").c_str(),"w");
  if(!file)return 5;fputs(log.data(),file);fclose(file);if(rc)return 6;
  unsigned errors=0;unsigned long random=0xd1b54a32d192ed03UL;
  for(unsigned i=0;i<4096;++i) {
   random^=random<<13;random^=random>>7;random^=random<<17;
   unsigned long value=i==0?0:i==1?~0UL:i<66?1UL<<(i-2):i<130?~(1UL<<(i-66)):random;
   if(i>=130 && i-130<boundaries.size())value=boundaries[i-130];
   unsigned int narrow=value,nz32=narrow?narrow:1;unsigned long nz64=value?value:1;
   unsigned long expected[]={clz32_zero(narrow),ctz32_zero(narrow),clz64_zero(value),ctz64_zero(value),
       clz32_nonzero(nz32),ctz32_nonzero(nz32),clz64_nonzero(nz64),ctz64_nonzero(nz64),pop32(narrow),pop64(value),
       div32_5(narrow),div32_7(narrow),div32_high(narrow),sdiv32_5(narrow),sdiv32_neg7(narrow),rem32_5(narrow),srem32_5(narrow),
       mask32_immediate(narrow),mask32_register(narrow,value>>17),mask64_immediate(value),mask64_register(value,value>>17),
       div32_chain7(narrow),div32_chain19(narrow),shrink64(value),shrink32(narrow)};
   bit_count_context actual{};actual.input=value;
   bpf_test_run_opts opts{};opts.sz=sizeof(opts);opts.ctx_in=&actual;opts.ctx_size_in=sizeof(actual);
   if(bpf_prog_test_run_opts(bpf_program__fd(program),&opts)||opts.retval)return 7;
   static_assert(sizeof(actual.counts)==sizeof(expected));
   for(unsigned n=0;n<std::size(expected);++n)errors+=actual.counts[n]!=expected[n];
  }
  printf("%s,4096,%u,ordinary,0\n",label.c_str(),errors);
  bpf_object__close(object);if(errors)return 8;
 }
 return 0;
}
