// SPDX-License-Identifier: GPL-2.0-only
#include "measure.h"
#include "manager.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sched.h>
#include <string>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <vector>
extern "C" {
extern wk_crc_owner wk_crc_native_owned_original,wk_crc_native_owned_proposal;
int wk_crc_native_original(wk_crc_price_request *),wk_crc_native_proposal(wk_crc_price_request *);
unsigned long long wk_native_clock(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
}
[[noreturn]] static void fail(const char *s){perror(s);_exit(91);}
static int map_fd(bpf_object *object,unsigned size){bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")&&bpf_map__value_size(map)==size)return bpf_map__fd(map);return -1;}
static bpf_object *load(const char *file,const std::string &label){
 static char log[16<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
 auto *object=bpf_object__open_file(file,&options);if(libbpf_get_error(object))fail("open object");int rc=bpf_object__load(object);std::ofstream("/output/"+label+"-verifier.log")<<log;if(rc)fail("load object");return object;
}
static void invoke(int fd,void *request,unsigned size){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=request;options.ctx_size_in=size;if(bpf_prog_test_run_opts(fd,&options)||options.retval)fail("program run");}
struct Arm {
 std::string name;unsigned version;int fd=-1,owned=-1,manager_fd=-1,manager_map=-1;wk_crc_owner *owner=nullptr;
 bpf_object *base=nullptr,*manager=nullptr,*provider=nullptr;struct rt_sha_manager_state state={};
};
static int operation(Arm &arm,unsigned op){unsigned key=0;rt_sha_command c={op,0};invoke(arm.manager_fd,&c,sizeof(c));if(bpf_map_lookup_elem(arm.manager_map,&key,&arm.state))fail("manager read");return c.result;}
static void jit(int fd,const btf *types,const std::string &label,std::ofstream &functions,std::ofstream &programs,unsigned source_slots){
 bpf_prog_info info={};unsigned bytes=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&bytes))fail("program info");
 programs<<label<<','<<source_slots<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<'\n';programs.flush();
 std::vector<unsigned char> code(info.jited_prog_len);std::vector<unsigned long long> addresses(info.nr_jited_ksyms);std::vector<unsigned> lengths(info.nr_jited_func_lens);std::vector<bpf_func_info> metadata(info.nr_func_info);
 info={};info.jited_prog_len=code.size();info.nr_jited_ksyms=addresses.size();info.nr_jited_func_lens=lengths.size();info.nr_func_info=metadata.size();info.func_info_rec_size=sizeof(bpf_func_info);info.jited_prog_insns=(unsigned long long)code.data();info.jited_ksyms=(unsigned long long)addresses.data();info.jited_func_lens=(unsigned long long)lengths.data();info.func_info=(unsigned long long)metadata.data();bytes=sizeof(info);
 if(bpf_prog_get_info_by_fd(fd,&info,&bytes)||metadata.size()>lengths.size()||addresses.size()!=lengths.size())fail("JIT info");unsigned offset=0;
 for(unsigned i=0;i<lengths.size();++i){auto *type=i<metadata.size()?btf__type_by_id(types,metadata[i].type_id):nullptr;if((i<metadata.size()&&!type)||offset+lengths[i]>code.size())fail("JIT layout");const char *name=type?btf__name_by_offset(types,type->name_off):"<kernel-generated>";functions<<label<<','<<i<<','<<name<<','<<(i<metadata.size()?metadata[i].insn_off:0)<<','<<addresses[i]<<','<<lengths[i]<<'\n';std::ofstream output("/output/"+label+"-"+std::to_string(i)+".jit",std::ios::binary);output.write((char*)code.data()+offset,lengths[i]);offset+=lengths[i];}
 functions.flush();if(offset!=code.size())fail("JIT bytes");
}
static void setup(Arm &arm,std::ofstream &transitions,std::ofstream &functions,std::ofstream &programs){
 arm.base=load("/base.o",arm.name+"-base");auto *p=bpf_object__find_program_by_name(arm.base,"wk_crc_price_entry");if(!p)fail("entry");arm.fd=bpf_program__fd(p);arm.owned=map_fd(arm.base,sizeof(wk_crc_owner));if(arm.owned<0)fail("owned map");void *memory=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,arm.owned,0);if(memory==MAP_FAILED)fail("owner mmap");arm.owner=(wk_crc_owner*)memory;
 if(arm.name!="base"){
  arm.manager=load("/manager.o",arm.name+"-manager");p=bpf_object__find_program_by_name(arm.manager,"rt_sha_manager");if(!p)fail("manager");arm.manager_fd=bpf_program__fd(p);arm.manager_map=map_fd(arm.manager,sizeof(arm.state));if(arm.manager_map<0)fail("manager map");
  auto id=btf__find_by_name_kind(bpf_object__btf(arm.base),"rt_crc_apply",BTF_KIND_FUNC);if(id<=0)fail("export BTF");
  arm.provider=bpf_object__open_file(("/"+arm.name+".o").c_str(),nullptr);if(libbpf_get_error(arm.provider))fail("provider open");p=bpf_object__find_program_by_name(arm.provider,"rt_crc_apply");if(!p||bpf_program__set_attach_target(p,arm.fd,"rt_crc_apply"))fail("attach target");auto *map=bpf_object__find_map_by_name(arm.provider,".bss");if(!map||bpf_map__reuse_fd(map,arm.owned)||bpf_object__prepare(arm.provider))fail("prepare provider");
  std::ifstream required("/required.bin",std::ios::binary),candidate("/candidate.bin",std::ios::binary);required.read((char*)&arm.state.required,sizeof(arm.state.required));candidate.read((char*)&arm.state.candidate,sizeof(arm.state.candidate));if(!required||!candidate)fail("contracts");
  static char log[16<<20];memset(log,0,sizeof(log));arm.state.description={(unsigned)bpf_program__type(p),bpf_program__flags(p),(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(arm.provider)),bpf_program__func_info_cnt(p),sizeof(log),4,(unsigned long long)log};if(arm.state.description.instructions>8192||arm.state.description.functions>64)fail("manager buffers");memcpy(arm.state.instructions,bpf_program__insns(p),arm.state.description.instructions*sizeof(bpf_insn));memcpy(arm.state.functions,bpf_program__func_info(p),arm.state.description.functions*sizeof(bpf_func_info));arm.state.attachment={bpf_program__expected_attach_type(p),(unsigned)id,(unsigned)arm.fd};arm.state.target_fd=arm.fd;arm.state.target_btf_id=id;unsigned key=0;if(bpf_map_update_elem(arm.manager_map,&key,&arm.state,BPF_ANY))fail("manager state");
  for(unsigned op:{0U,1U,2U}){auto begin=wk_native_clock();int rc=operation(arm,op);transitions<<arm.name<<','<<op<<','<<wk_native_clock()-begin<<','<<rc<<'\n';transitions.flush();std::ofstream("/output/"+arm.name+"-verifier.log")<<log;if(rc<0)fail("publication");}
  jit(arm.state.program_fd,bpf_object__btf(arm.provider),arm.name+"-extension",functions,programs,bpf_program__insn_cnt(p));
 }
 p=bpf_object__find_program_by_name(arm.base,"wk_crc_price_entry");jit(arm.fd,bpf_object__btf(arm.base),arm.name+"-base",functions,programs,bpf_program__insn_cnt(p));
}
static void input(wk_crc_owner *owner,unsigned seed){owner->crc=seed;owner->calls=owner->last=0;for(unsigned i=0;i<8192;++i)owner->input[i]=u8(i*29+seed);}
int main(int argc,char **argv){
 if(argc!=4)return 2;std::string mode=argv[1];bool compiled=mode!="native",qualify=mode=="qualify";unsigned repeat=std::stoul(argv[2]),maximum=std::stoul(argv[3]);
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");{std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 auto clock=[](){std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string name;in>>name;return name;};if(clock()!="hpet")fail("clocksource");
 std::vector<Arm> arms;for(auto name:compiled?std::vector<std::string>{"base","unchanged","proposal"}:std::vector<std::string>{"base","proposal"})arms.push_back({name,name=="base"?1U:name=="unchanged"?2U:3U});
 std::ofstream transitions("/output/transitions.csv"),functions("/output/functions.csv"),programs("/output/programs.csv");transitions<<"phase,operation,elapsed_ns,result\n";functions<<"label,index,function,insn_off,address,jit_bytes\n";programs<<"label,source_slots,translated_slots,jit_bytes,program_type\n";
 if(compiled)for(auto &arm:arms)setup(arm,transitions,functions,programs);else for(auto &arm:arms)arm.owner=arm.name=="proposal"?&wk_crc_native_owned_proposal:&wk_crc_native_owned_original;
 std::ofstream checks("/output/checks.csv");checks<<"phase,seed,length,count,crc,expected,calls,sum\n";
 auto run=[&](Arm &arm,wk_crc_price_request &request){if(compiled)invoke(arm.fd,&request,sizeof(request));else if((arm.name=="proposal"?wk_crc_native_proposal:wk_crc_native_original)(&request))fail("native run");};
 for(auto &arm:arms)for(unsigned seed:{0U,1U,0x80000000U,0xffffffffU})for(unsigned length:{0U,1U,7U,8U,63U,64U,127U,128U,8191U,8192U}){
  input(&wk_crc_native_owned_original,seed);wk_crc_price_request oracle={1,length,0,0};if(wk_crc_native_original(&oracle))fail("oracle");auto expected=wk_crc_native_owned_original.crc;input(arm.owner,seed);wk_crc_price_request request={1,length,0,0};run(arm,request);checks<<arm.name<<','<<seed<<','<<length<<",1,"<<arm.owner->crc<<','<<expected<<','<<arm.owner->calls<<','<<request.sum<<'\n';checks.flush();if(arm.owner->crc!=expected||arm.owner->calls!=1||arm.owner->last!=length||request.sum!=arm.version)fail("CRC boundary");
 }
 std::ofstream samples("/output/cases.csv");samples<<"phase,block,length,count,seed,crc,calls,last,sum,inner_ns,job_ns,replays\n";
 const std::vector<std::vector<unsigned>> orders={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
 if(!qualify)for(unsigned block=0;block<32;++block){std::vector<unsigned> lengths={0,8,64,1024,8192};if((block+repeat)&1)std::reverse(lengths.begin(),lengths.end());for(unsigned length:lengths){std::vector<unsigned> counts={0,maximum/16,maximum/4,maximum};if(block&1)std::reverse(counts.begin(),counts.end());for(unsigned count:counts){
  unsigned seed=(block+1)*2654435761U+length;input(&wk_crc_native_owned_original,seed);wk_crc_price_request reference={count,length,0,0};if(wk_crc_native_original(&reference))fail("reference");unsigned expected=wk_crc_native_owned_original.crc;
  auto order=compiled?orders[block%6]:std::vector<unsigned>{0,1};if(!compiled&&(block&1))std::reverse(order.begin(),order.end());if(repeat==2)std::reverse(order.begin(),order.end());
  for(unsigned index:order){auto &arm=arms[index];input(arm.owner,seed);auto begin=wk_native_clock();unsigned long long elapsed=0;wk_crc_price_request request={count,length,0,0};for(unsigned replay=0;replay<8;++replay){arm.owner->crc=seed;arm.owner->calls=arm.owner->last=0;request.sum=request.elapsed=0;run(arm,request);if(arm.owner->crc!=expected||arm.owner->calls!=count||arm.owner->last!=(count?length:0)||request.sum!=(unsigned long long)count*arm.version)fail("CRC timed output");elapsed+=request.elapsed;}auto job=wk_native_clock()-begin;samples<<arm.name<<','<<block<<','<<length<<','<<count<<','<<seed<<','<<arm.owner->crc<<','<<arm.owner->calls<<','<<arm.owner->last<<','<<request.sum<<','<<elapsed/8<<','<<job<<",8\n";samples.flush();}
 }}}
 for(auto &arm:arms){if(arm.provider){for(unsigned op:{3U,4U})if(operation(arm,op))fail("restore");bpf_object__close(arm.provider);}if(arm.owner&&compiled)munmap(arm.owner,12288);if(arm.manager)bpf_object__close(arm.manager);if(arm.base)bpf_object__close(arm.base);}
 std::ofstream("/output/clock.csv")<<"start,end\nhpet,"<<clock()<<'\n';if(clock()!="hpet")fail("clock changed");std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
