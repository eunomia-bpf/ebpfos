// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <array>
#include "abi.h"
struct Spec {unsigned id;std::string variant,path;};
struct Loaded {Spec spec;unsigned copy; bpf_object *object;int fd,map;};
struct Expected {U64 result,digest,hash;};
static U64 hash(const Trial &s){U64 h=1469598103934665603ULL;for(auto c:s.text)h=(h^c)*1099511628211ULL;for(auto c:s.second)h=(h^c)*1099511628211ULL;return h;}
static Trial input(unsigned id,unsigned cohort,unsigned repetitions,unsigned empty){
 Trial s={};unsigned lengths[]={0,8,32,64};unsigned n=lengths[cohort];
 s.cell[0]=cohort==0?18:cohort==1?127:cohort==2?2097168:4294967280ULL;s.cell[1]=cohort==0?0:cohort==1?3:cohort==2?5:12;s.cell[2]='x';s.cell[159]=id;
 for(unsigned i=0;i<n;i++)s.text[i]=s.second[i]="abc"[i%3];
 if(id==10||id==12||id==15||id==19)s.cell[1]=n+1;
 if(id==17||id==20)strcpy((char*)s.second,"abc");
 if(id==18)strcpy((char*)s.second,"x");
 if(id==20)strcpy((char*)s.second,"x");
 if(id==15)for(unsigned i=0;i<n;i++)s.second[i]-=32;
 if(id==16){memset(s.text,' ',n);s.text[n]='x';s.text[n+1]=0;}
 if(id==5)strcpy((char*)s.text,cohort==0?"0":cohort==1?"true":cohort==2?"false":"maybe");
 if(id==6||id==7){s.cell[0]=cohort==0?0:cohort==1?12:cohort==2?360:65535;s.cell[1]=cohort==0?7:cohort==1?18:cohort==2?48:255;}
 if(id==8)s.cell[0]|=1;
 if(id>=21){s.cell[0]=cohort==0?0:cohort==1?8:cohort==2?U64(-1):2;s.cell[1]=cohort==3?2:0;}
 s.repetitions=repetitions;s.empty=empty;return s;
}
static void binary(const std::string &p,const void *v,size_t n){std::ofstream f(p,std::ios::binary);f.write((const char*)v,n);}
static int metadata(Loaded &l,FILE *programs,FILE *functions){
 bpf_prog_info count={};unsigned size=sizeof(count);if(bpf_obj_get_info_by_fd(l.fd,&count,&size))return 1;
 std::vector<unsigned char> jit(count.jited_prog_len),xlated(count.xlated_prog_len);
 std::vector<unsigned> lens(count.nr_jited_func_lens);
 std::vector<U64> addresses(count.nr_jited_ksyms);
 std::vector<bpf_func_info> funcs(count.nr_func_info);
 bpf_prog_info info={};info.jited_prog_len=jit.size();info.jited_prog_insns=(U64)jit.data();info.xlated_prog_len=xlated.size();info.xlated_prog_insns=(U64)xlated.data();
 info.nr_jited_func_lens=lens.size();info.jited_func_lens=(U64)lens.data();info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(U64)addresses.data();info.nr_func_info=funcs.size();info.func_info_rec_size=sizeof(bpf_func_info);info.func_info=(U64)funcs.data();size=sizeof(info);
 if(bpf_obj_get_info_by_fd(l.fd,&info,&size))return 2;
 std::string stem="/output/jit-"+std::to_string(l.spec.id)+"-"+l.spec.variant+"-"+std::to_string(l.copy);
 binary(stem+".bin",jit.data(),jit.size());binary(stem+".bpf",xlated.data(),xlated.size());
 fprintf(programs,"%u,%s,%u,%u,%u,%u,%u\n",l.spec.id,l.spec.variant.c_str(),l.copy,info.id,info.xlated_prog_len/8,info.jited_prog_len,info.verified_insns);
 const btf *types=bpf_object__btf(l.object);
 for(unsigned i=0;i<funcs.size();i++){const btf_type *t=btf__type_by_id(types,funcs[i].type_id);const char *name=t?btf__name_by_offset(types,t->name_off):"?";
 fprintf(functions,"%u,%s,%u,%u,%s,%u,%u,%llu\n",l.spec.id,l.spec.variant.c_str(),l.copy,i,name,funcs[i].insn_off,i<lens.size()?lens[i]:0,i<addresses.size()?addresses[i]:0);}
 return 0;
}
int main(int argc,char **argv){
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 7;
 if(argc!=2)return 2;std::string mode=argv[1];bool native=mode=="native",admit=mode=="admit";
 std::vector<Spec> specs;std::ifstream manifest("/manifest.csv");std::string line;getline(manifest,line);
 while(getline(manifest,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream in(line);Spec s;if(in>>s.id>>s.variant>>s.path)specs.push_back(s);}
 if(specs.empty())return 3;
 std::vector<Loaded> loaded;FILE *programs=fopen("/output/programs.csv","w"),*functions=fopen("/output/functions.csv","w");
 fprintf(programs,"id,variant,copy,program_id,bpf_slots,jit_bytes,verified_insns\n");fprintf(functions,"id,variant,copy,ordinal,function,bpf_offset,jit_bytes,address\n");
 unsigned failed=0;
 if(!native)for(auto &spec:specs)for(unsigned copy=0;copy<(admit?1U:3U);copy++){
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
  auto *object=bpf_object__open_file(spec.path.c_str(),&opts);if(libbpf_get_error(object)){failed++;continue;}
  auto *program=bpf_object__next_program(object,nullptr);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  int rc=bpf_object__load(object);std::string key=std::to_string(spec.id)+"-"+spec.variant+"-"+std::to_string(copy);
  std::ofstream("/output/verifier-"+key+".log")<<log.data();
  if(rc){fprintf(stderr,"LOAD_FAILED,%s,%d\n",key.c_str(),rc);failed++;bpf_object__close(object);continue;}
  int map=-1;bpf_map *m;bpf_object__for_each_map(m,object)if(strstr(bpf_map__name(m),".bss")&&bpf_map__value_size(m)==sizeof(Trial))map=bpf_map__fd(m);
  if(map<0){failed++;bpf_object__close(object);continue;}
  Loaded item{spec,copy,object,bpf_program__fd(program),map};if(metadata(item,programs,functions)){failed++;bpf_object__close(object);continue;}loaded.push_back(item);
 }
 fclose(programs);fclose(functions);
 if(admit){for(auto &l:loaded)bpf_object__close(l.object);fprintf(stderr,"ADMISSION,loaded=%zu,failed=%u\n",loaded.size(),failed);return failed?4:0;}
 if(failed){for(auto &l:loaded)bpf_object__close(l.object);return 4;}
 int device=native?open("/dev/proto_dispatch",O_RDWR):-1;if(native&&device<0)return 5;
 auto execute=[&](Loaded *l,Trial &s){if(native)return ioctl(device,COST_RUN,&s);unsigned key=0;if(bpf_map_update_elem(l->map,&key,&s,BPF_ANY))return -1;bpf_test_run_opts t={};t.sz=sizeof(t);if(bpf_prog_test_run_opts(l->fd,&t)||t.retval)return -2;return bpf_map_lookup_elem(l->map,&key,&s);};
 std::map<std::array<unsigned,4>,Expected> oracle;
 if(!native){std::ifstream f("/oracle.csv");getline(f,line);while(getline(f,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream in(line);unsigned id,c,r,e;Expected x;if(in>>id>>c>>r>>e>>x.result>>x.digest>>x.hash)oracle[{id,c,r,e}]=x;}}
 FILE *expected=native?fopen("/output/oracle.csv","w"):nullptr;if(expected)fprintf(expected,"id,cohort,repetitions,empty,result,digest,hash\n");
 FILE *samples=fopen("/output/samples.csv","w");fprintf(samples,"id,variant,copy,cohort,repetitions,trial,empty,elapsed_ns,result,digest,hash,exhausted,steps,errors\n");
 if(native){loaded.clear();for(unsigned i=0;i<24;i++)loaded.push_back({{i,"native",""},0,nullptr,-1,-1});}
 unsigned errors=0;
 for(unsigned cohort=0;cohort<4;cohort++)for(unsigned rep:{1U,32U}){
  for(auto &l:loaded){if(l.spec.variant=="linear"&&rep!=1)continue;
   for(unsigned empty=0;empty<2;empty++){Trial s=input(l.spec.id,cohort,rep,empty);int rc=execute(&l,s);if(rc||s.exhausted){fprintf(stderr,"WARMUP_FAILED,%u,%s,%d,%llu\n",l.spec.id,l.spec.variant.c_str(),rc,s.exhausted);errors++;continue;}
    auto key=std::array<unsigned,4>{l.spec.id,cohort,rep,empty};Expected x{s.result,s.digest,hash(s)};
    if(native){oracle[key]=x;fprintf(expected,"%u,%u,%u,%u,%llu,%llu,%llu\n",l.spec.id,cohort,rep,empty,x.result,x.digest,x.hash);}
    else {auto n=oracle.find(key);if(n==oracle.end()||x.result!=n->second.result||x.digest!=n->second.digest||x.hash!=n->second.hash)errors++;}
   }
  }
  if(errors)break;
  unsigned trials=rep==1?127:31;
  for(unsigned trial=0;trial<trials;trial++)for(unsigned position=0;position<loaded.size();position++){
   auto &l=loaded[(position+trial)%loaded.size()];if(l.spec.variant=="linear"&&(rep!=1||trial>=63))continue;
   for(unsigned order=0;order<2;order++){unsigned empty=(order+trial+l.copy)%2;Trial s=input(l.spec.id,cohort,rep,empty);int rc=execute(&l,s);Expected x=oracle.at({l.spec.id,cohort,rep,empty});U64 h=hash(s);
    unsigned bad=rc||s.exhausted||s.result!=x.result||s.digest!=x.digest||h!=x.hash;errors+=bad;
    fprintf(samples,"%u,%s,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",l.spec.id,l.spec.variant.c_str(),l.copy,cohort,rep,trial,empty,s.elapsed,s.result,s.digest,h,s.exhausted,s.steps,bad);
   }
  }
 }
 fclose(samples);if(expected)fclose(expected);if(native)close(device);else for(auto &l:loaded)bpf_object__close(l.object);
 fprintf(stderr,"COMPLETE,mode=%s,errors=%u\n",mode.c_str(),errors);return errors?6:0;
}
