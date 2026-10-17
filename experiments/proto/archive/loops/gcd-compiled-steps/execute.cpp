// SPDX-License-Identifier: GPL-2.0-only
// Native saved source, native compiler cut, and actual stock-JIT step returns.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <cstdarg>
#include <sched.h>
#include "cases.h"
#include <vector>
extern "C" {
 int32_t efficient_ffs_key=1;
 U native_gcd_1(U*),native_gcd_4(U*),native_gcd_16(U*);
}
static int diagnostic(enum libbpf_print_level, const char *format, va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 const char *filename=strrchr(argv[1],'/');unsigned q=atoi(filename?filename+1:argv[1]);if(q!=1&&q!=4&&q!=16)return 2;
 libbpf_set_print(diagnostic);
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 2;
 std::vector<char> log(16*1024*1024);
 LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&open);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int saved=errno;
 char path[128];snprintf(path,sizeof(path),"/output/%u.verifier",q);FILE *f=fopen(path,"w");if(!f)return 3;fwrite(log.data(),1,strnlen(log.data(),log.size()),f);fclose(f);
 snprintf(path,sizeof(path),"/output/%u.meta.json",q);f=fopen(path,"w");if(!f)return 3;
 if(rc){fprintf(f,"{\"rc\":%d,\"errno\":%d,\"quantum\":%u,\"stage\":\"load\"}\n",rc,saved,q);fclose(f);return 3;}
 auto *program=bpf_object__next_program(object,nullptr);int pfd=bpf_program__fd(program),frames=-1,selectorKey=-1;unsigned bytes=0,keybytes=0;
 bpf_map *map;bpf_object__for_each_map(map,object){
  if(strstr(bpf_map__name(map),".bss")){frames=bpf_map__fd(map);bytes=bpf_map__value_size(map);}
  if(strstr(bpf_map__name(map),".data")){selectorKey=bpf_map__fd(map);keybytes=bpf_map__value_size(map);}
 }
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(pfd,&info,&size))return 4;
 fprintf(f,"{\"rc\":0,\"errno\":%d,\"quantum\":%u,\"stage\":\"load\",\"translated_slots\":%u,\"jit_bytes\":%u,\"frame_map_bytes\":%u,\"key_map_bytes\":%u}\n",saved,q,info.xlated_prog_len/8,info.jited_prog_len,bytes,keybytes);fclose(f);
 if(frames<0||selectorKey<0||bytes!=(2*STATE_SLOTS+1)*8||keybytes!=4||!info.jited_prog_len)return 4;
 FILE *reference=fopen("/oracle.csv","r");if(!reference)return 4;char line[256];if(!fgets(line,sizeof(line),reference))return 4;
 auto step=q==1?native_gcd_1:q==4?native_gcd_4:native_gcd_16;
 uint32_t mapkey=0;unsigned errors=0,cases=0;U totalCalls=0,totalPending=0;
 puts("kind,a,b,key,mutate,quantum,source,oracle,answer,calls,pending,status_errors,state_errors,result_errors,done_errors,invalid_errors,relocation_errors,test_run_errors");
 auto run=[&](const char *kind,U a,U b){for(int initialKey:{0,1}){
  char savedKind[64];unsigned long long savedA,savedB,savedSource,savedOracle;int savedKey;
  if(!fgets(line,sizeof(line),reference)||sscanf(line,"%63[^,],%llu,%llu,%d,%llu,%llu",savedKind,&savedA,&savedB,&savedKey,&savedSource,&savedOracle)!=6||strcmp(kind,savedKind)||savedA!=a||savedB!=b||savedKey!=initialKey){fprintf(stderr,"native input mismatch\n");exit(4);}
  for(unsigned mutate:{0,1}){
  U source=savedSource,expected=savedOracle;
  std::vector<U> image(2*STATE_SLOTS+1),output(image.size());image[0]=a;image[1]=b;auto native=std::make_unique<std::vector<U>>(STATE_SLOTS);(*native)[0]=a;(*native)[1]=b;
  unsigned index=0,calls=0,pending=0,statusErrors=0,stateErrors=0,resultErrors=source!=expected,doneErrors=0,invalidErrors=0,relocationErrors=0,runErrors=0;U status=0;
  int32_t activeKey=initialKey;
  auto setMaps=[&](){return bpf_map_update_elem(frames,&mapkey,image.data(),BPF_ANY)||bpf_map_update_elem(selectorKey,&mapkey,&activeKey,BPF_ANY);};
  auto execute=[&](){LIBBPF_OPTS(bpf_test_run_opts,opts);int result=bpf_prog_test_run_opts(pfd,&opts);if(result){if(!runErrors)fprintf(stderr,"test-run rc=%d errno=%d\n",result,errno);++runErrors;}if(bpf_map_lookup_elem(frames,&mapkey,output.data()))++runErrors;return U(opts.retval);};
  while(status==0&&calls<1024){
   if(setMaps()){++runErrors;break;}efficient_ffs_key=activeKey;U nativeStatus=step(native->data());status=execute();calls++;statusErrors+=status!=nativeStatus;
   stateErrors+=memcmp(output.data()+index*STATE_SLOTS,native->data(),STATE_SLOTS*8)!=0;
   stateErrors+=memcmp(output.data()+(1-index)*STATE_SLOTS,image.data()+(1-index)*STATE_SLOTS,STATE_SLOTS*8)!=0||output.back()!=index;
   image=output;
   if(status==0){
    pending++;unsigned next=1-index;memcpy(image.data()+next*STATE_SLOTS,image.data()+index*STATE_SLOTS,STATE_SLOTS*8);std::fill(image.begin()+index*STATE_SLOTS,image.begin()+(index+1)*STATE_SLOTS,0xa5a5a5a5a5a5a5a5ULL);index=next;image.back()=index;
    auto fresh=std::make_unique<std::vector<U>>(*native);relocationErrors+=fresh->data()==native->data();native.swap(fresh);
    if(mutate){activeKey=1-initialKey;image[index*STATE_SLOTS]=(*native)[0]=0;image[index*STATE_SLOTS+1]=(*native)[1]=UINT64_MAX;}
   }
   if(statusErrors||stateErrors||runErrors)break;
  }
  U answer=image[index*STATE_SLOTS+3];resultErrors+=status!=1||answer!=expected||(*native)[3]!=expected;
  if(status==1&&!runErrors){
   if(setMaps())++runErrors;U again=execute();doneErrors+=again!=1||output!=image;
   image[index*STATE_SLOTS+2]=99;if(setMaps())++runErrors;again=execute();invalidErrors+=again!=2||output!=image;
  }
  errors+=statusErrors+stateErrors+resultErrors+doneErrors+invalidErrors+relocationErrors+runErrors;cases++;totalCalls+=calls;totalPending+=pending;
  printf("%s,%llu,%llu,%d,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",kind,(unsigned long long)a,(unsigned long long)b,initialKey,mutate,q,(unsigned long long)source,(unsigned long long)expected,(unsigned long long)answer,calls,pending,statusErrors,stateErrors,resultErrors,doneErrors,invalidErrors,relocationErrors,runErrors);
 }}};
 each_input(run);if(fgets(line,sizeof(line),reference))return 4;fclose(reference);
 fprintf(stderr,"q=%u cases=%u errors=%u calls=%llu pending=%llu slots=%u\n",q,cases,errors,(unsigned long long)totalCalls,(unsigned long long)totalPending,STATE_SLOTS);bpf_object__close(object);return errors?5:0;
}
