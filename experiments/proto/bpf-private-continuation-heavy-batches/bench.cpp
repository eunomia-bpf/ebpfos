#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <utility>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
#include <linux/perf_event.h>
#include <x86intrin.h>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data={};
int first4_entry(void *);
int last4_entry(void *);
int first16_entry(void *);
int last16_entry(void *);
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
static void dump(int fd, bpf_object *object, const std::string &prefix) {
  bpf_prog_info sizes = {}; unsigned size = sizeof(sizes);
  if (bpf_obj_get_info_by_fd(fd, &sizes, &size)) { perror("info sizes"); exit(4); }
  std::vector<unsigned char> jit(sizes.jited_prog_len), xlated(sizes.xlated_prog_len);
  std::vector<uint32_t> lengths(sizes.nr_jited_func_lens);
  std::vector<uint64_t> addresses(sizes.nr_jited_ksyms);
  std::vector<bpf_func_info> functions(sizes.nr_func_info);
  bpf_prog_info info = {};
  info.jited_prog_len = jit.size(); info.jited_prog_insns = uintptr_t(jit.data());
  info.xlated_prog_len = xlated.size(); info.xlated_prog_insns = uintptr_t(xlated.data());
  info.nr_jited_func_lens = lengths.size(); info.jited_func_lens = uintptr_t(lengths.data());
  info.nr_jited_ksyms = addresses.size(); info.jited_ksyms = uintptr_t(addresses.data());
  info.nr_func_info = functions.size(); info.func_info_rec_size = sizeof(bpf_func_info);
  info.func_info = uintptr_t(functions.data()); size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("info bytes"); exit(5); }
  if (!info.jited_prog_len || info.nr_jited_func_lens != info.nr_jited_ksyms ||
      info.nr_func_info != info.nr_jited_func_lens) exit(6);
  writeFile(prefix + ".xlated", xlated.data(), info.xlated_prog_len);
  FILE *meta = fopen((prefix + ".meta.json").c_str(), "w"); if (!meta) exit(2);
  fprintf(meta, "{\"translated_slots\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.xlated_prog_len / 8, info.jited_prog_len);
  size_t offset = 0;
  for (unsigned i = 0; i < info.nr_jited_func_lens; ++i) {
    if (offset + lengths[i] > info.jited_prog_len) exit(6);
    auto *type = btf__type_by_id(bpf_object__btf(object), functions[i].type_id);
    const char *name = type ? btf__name_by_offset(bpf_object__btf(object), type->name_off) : "";
    writeFile(prefix + ".f" + std::to_string(i) + ".bin", jit.data() + offset, lengths[i]);
    fprintf(meta, "%s{\"index\":%u,\"name\":\"%s\",\"bpf_offset\":%u,\"address\":%llu,\"bytes\":%u}",
            i ? "," : "", i, name ? name : "", functions[i].insn_off,
            (unsigned long long)addresses[i], lengths[i]);
    offset += lengths[i];
  }
  fputs("]}\n", meta); fclose(meta);
  if (offset != info.jited_prog_len) exit(6);
}
static Data input(unsigned distribution, unsigned pattern) {
  Data result = {}; result.observed = ~0UL;
  std::array<unsigned,64> order;
  for (unsigned i=0;i<64;++i) order[i]=i;
  std::mt19937_64 random(0x72616e646f6d0701ULL);
  for (unsigned i=63;i;--i) std::swap(order[i],order[std::uniform_int_distribution<unsigned>(0,i)(random)]);
  for (unsigned i=0;i<256;++i) {
    unsigned base=order[i%64],target=base<57?0:1+base-57;
    if (distribution && (target==0 || target==7)) target=7-target;
    result.inputs[i]={112UL,base%4==0?0UL:base%4==1?1UL:base%4==2?~0UL:0x9e3779b97f4a7c15UL,target};
  }
  std::mt19937_64 walk(0x72616e646f6d0a01ULL);
  for(unsigned i=0;i<256;++i) {
    unsigned char choices[4]={0,1,static_cast<unsigned char>(i&1),static_cast<unsigned char>(walk()&1)};
    result.commands[i]=choices[pattern];
  }
  return result;
}
static Data oracle(Data value,unsigned visits,unsigned *final_index=nullptr) {
  unsigned index=0;value.result=0;value.observed=~0UL;
  for(unsigned cursor=0;cursor<visits;++cursor) {
    auto in=value.inputs[index];auto p=in.selector&7;auto n=in.count&127;auto x=in.seed^MIX(p);
    for(unsigned long j=0;j<n;++j) {x=x*1664525UL+1013904223UL;value.observed=x;}
    value.result+=x+TAG(p);index=(index+((value.commands[cursor]&1)?-1U:1U))&255;
  }
  if(final_index) *final_index=index;
  return value;
}
static void install(const Data &value) {memcpy(const_cast<Data *>(&native_data),&value,sizeof(value));}
static Data snapshot() {Data value;memcpy(&value,const_cast<const Data *>(&native_data),sizeof(value));return value;}
static bool unchanged(const Data &value,const Data &source) {
  return !memcmp(value.inputs,source.inputs,sizeof(value.inputs)) && !memcmp(value.commands,source.commands,sizeof(value.commands)) && value.records==source.records;
}
static constexpr std::array<const char *,4> names={"first4","last4","first16","last16"};
using NativeEntry=int (*)(void *);
static constexpr std::array<NativeEntry,4> native_entries={first4_entry,last4_entry,first16_entry,last16_entry};
static bool matches(const Data &actual,const Data &source,unsigned visits) {
  unsigned index;auto expected=oracle(source,visits,&index);
  return actual.result==expected.result && actual.observed==expected.observed &&
    actual.state.sum==expected.result && actual.state.cursor==visits && actual.state.index==index &&
    actual.state.end==(source.records&255) && unchanged(actual,source);
}
constexpr unsigned trials=31, copies=3, forms=5, group_orders=2;
__attribute__((noinline)) static int empty_native(void *) {asm volatile("" ::: "memory");return 0;}
struct Counter {uint64_t cycles,enabled,running;};
static Counter counter(int fd) {
  Counter value;
  if(read(fd,&value,sizeof(value))!=sizeof(value)) {perror("perf read");exit(3);}
  return value;
}
struct Sample {uint64_t cycles,ticks,enabled,running;};
static Sample measure(int perf,unsigned repetitions,NativeEntry native=nullptr) {
  unsigned long ctx[2]={0,39};auto before=counter(perf);
  _mm_lfence();auto start=__rdtsc();
  for(unsigned i=0;i<repetitions;++i) {
    if(native) native(ctx);else syscall(SYS_getpid);
  }
  unsigned aux;auto finish=__rdtscp(&aux);_mm_lfence();auto after=counter(perf);
  return {after.cycles-before.cycles,finish-start,after.enabled-before.enabled,after.running-before.running};
}
static int attach(int fd) {
  int link=bpf_raw_tracepoint_open("sys_enter",fd);
  if(link<0) {perror("attach");exit(5);}return link;
}
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  setvbuf(stdout,nullptr,_IONBF,0);
  std::string prefix=argv[2];unsigned native_checks=0,bpf_checks=0,timed=0;
  std::array<bpf_object *,copies*forms> objects={};std::array<int,copies*forms> programs={},maps={};
  for(unsigned slot=0;slot<objects.size();++slot) {
    unsigned load=slot/forms,form=slot%forms;
    std::string load_prefix=prefix+".load"+std::to_string(load);
    std::string name=form<names.size()?names[form]:"empty";
    std::vector<char> log(8*1024*1024);
    bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
    auto *object=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(object))return 3;
    objects[slot]=object;bpf_program *program;std::string entry=name+"_entry";
    bpf_object__for_each_program(program,object) bpf_program__set_autoload(program,std::string(bpf_program__name(program))==entry);
    auto *data_map=bpf_object__find_map_by_name(object,".data");if(!data_map)return 4;
    if(slot && bpf_map__reuse_fd(data_map,maps[0])) {perror("reuse data map");return 4;}
    errno=0;int rc=bpf_object__load(object),saved_errno=errno;
    writeFile(load_prefix+"."+name+".verifier",log.data(),strnlen(log.data(),log.size()));
    printf("load load=%u entry=%s rc=%d errno=%d\n",load,name.c_str(),rc,saved_errno);
    if(rc)return 4;
    program=bpf_object__find_program_by_name(object,entry.c_str());programs[slot]=bpf_program__fd(program);
    maps[slot]=bpf_map__fd(data_map);
    bpf_map_info map_info={};unsigned map_size=sizeof(map_info);
    if(bpf_map_get_info_by_fd(maps[slot],&map_info,&map_size))return 4;
    bpf_prog_info prog_info={};unsigned prog_size=sizeof(prog_info);
    if(bpf_obj_get_info_by_fd(programs[slot],&prog_info,&prog_size))return 4;
    std::vector<uint32_t> map_ids(prog_info.nr_map_ids);
    prog_info={};prog_info.nr_map_ids=map_ids.size();prog_info.map_ids=uintptr_t(map_ids.data());prog_size=sizeof(prog_info);
    if(bpf_obj_get_info_by_fd(programs[slot],&prog_info,&prog_size))return 4;
    unsigned shared_references=0;for(auto id:map_ids)shared_references+=id==map_info.id;
    printf("map load=%u entry=%s id=%u type=%u key_bytes=%u value_bytes=%u max_entries=%u flags=%u program_maps=%u shared_references=%u\n",
      load,name.c_str(),map_info.id,map_info.type,map_info.key_size,map_info.value_size,map_info.max_entries,map_info.map_flags,prog_info.nr_map_ids,shared_references);
    dump(programs[slot],object,load_prefix+"."+name);
    if(form==names.size())continue;
    int link=attach(programs[slot]);unsigned long ctx[2]={0,39};unsigned key=0;
    for(unsigned d=0;d<1;++d) for(unsigned pattern=0;pattern<1;++pattern) {
      unsigned nc=0,bc=0;
      for(unsigned n=0;n<256;++n) {
        Data source=input(d,pattern);source.records=n;source.result=0x98765432;source.state={123,~0U,17,~0U};
        install(source);native_entries[form](ctx);
        if(!matches(snapshot(),source,n))return 6;
        ++native_checks;++nc;
        if(bpf_map_update_elem(maps[slot],&key,&source,BPF_ANY))return 7;
        syscall(SYS_getpid);Data actual;
        if(bpf_map_lookup_elem(maps[slot],&key,&actual) || !matches(actual,source,n))return 8;
        ++bpf_checks;++bc;
      }
      printf("check load=%u entry=%s recurrence_iterations=112 distribution=%u pattern=%u counts=256 native_matches=%u bpf_matches=%u\n",load,names[form],d,pattern,nc,bc);
    }
    close(link);
  }
  perf_event_attr attr={};attr.size=sizeof(attr);attr.type=PERF_TYPE_HARDWARE;attr.config=PERF_COUNT_HW_CPU_CYCLES;
  attr.exclude_hv=1;attr.read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING;
  int perf=syscall(SYS_perf_event_open,&attr,0,-1,-1,0);
  if(perf<0) {perror("perf_event_open");return 9;}
  char clock[128]={};FILE *f=fopen("/sys/devices/system/clocksource/clocksource0/current_clocksource","r");
  if(f) {if(fgets(clock,sizeof(clock),f))clock[strcspn(clock,"\r\n")]=0;fclose(f);}
  printf("timer perf_type=hardware config=cpu_cycles task=user_kernel exclude_hv=1 tsc_ticks=separate clocksource=%s batch_lengths=16,64 trials=%u warmups=64 recurrence_iterations=112\n",clock,trials);
  f=fopen("/proc/cpuinfo","r");std::string cpu;char line[512];
  if(f) {while(fgets(line,sizeof(line),f))cpu+=line;fclose(f);}writeFile(prefix+".cpuinfo",cpu.data(),cpu.size());
  {
    unsigned d=0,pattern=0;
    unsigned long ctx[2]={0,39};unsigned key=0;
    for(unsigned trial=0;trial<trials;++trial) {
      for(unsigned cohort_position=0;cohort_position<2;++cohort_position) {
        unsigned c=(trial+cohort_position)%2;unsigned repetitions=c?64:16;constexpr unsigned warmups=64;
        Data source=input(d,pattern);source.records=255;source.result=0x98765432;source.state={123,~0U,17,~0U};
        for(unsigned group_order_position=0;group_order_position<group_orders;++group_order_position) {
          unsigned group_order=(trial+group_order_position)%group_orders;
          for(unsigned load_position=0;load_position<copies;++load_position) {
            unsigned load=(trial+(group_order?copies-1-load_position:load_position))%copies;
            for(unsigned order_position=0;order_position<2;++order_position) {
              unsigned order=(trial+load+order_position)%2;
              Sample bases[2];
              for(unsigned kind=0;kind<2;++kind) {
                int link=kind==0?attach(programs[load*forms+4]):-1;
                for(unsigned warm=0;warm<warmups;++warm) {if(kind)empty_native(ctx);else syscall(SYS_getpid);}
                bases[kind]=measure(perf,repetitions,kind?empty_native:nullptr);if(link>=0)close(link);
                auto b=bases[kind];
                printf("baseline group_order=%u group_order_position=%u load=%u load_position=%u cohort=%u cohort_position=%u distribution=%u pattern=%u trial=%u order=%u order_position=%u kind=%s repetitions=%u warmups=%u cycles=%lu ticks=%lu enabled=%lu running=%lu\n",group_order,group_order_position,load,load_position,c,cohort_position,d,pattern,trial,order,order_position,kind?"native":"bpf",repetitions,warmups,b.cycles,b.ticks,b.enabled,b.running);
              }
              for(unsigned position=0;position<8;++position) {
                unsigned which=(trial+(order?7-position:position))%8,form=which%4,kind=which/4,slot=load*forms+form;int link=-1;
                if(kind)install(source);
                else {if(bpf_map_update_elem(maps[slot],&key,&source,BPF_ANY))return 10;link=attach(programs[slot]);}
                for(unsigned warm=0;warm<warmups;++warm) {if(kind)native_entries[form](ctx);else syscall(SYS_getpid);}
                auto s=measure(perf,repetitions,kind?native_entries[form]:nullptr);if(link>=0)close(link);
                Data actual=kind?snapshot():Data{};
                if(!kind && bpf_map_lookup_elem(maps[slot],&key,&actual))return 11;
                if(!matches(actual,source,255))return 12;
                ++timed;auto b=bases[kind];
                printf("sample group_order=%u group_order_position=%u load=%u load_position=%u cohort=%u cohort_position=%u distribution=%u pattern=%u trial=%u order=%u order_position=%u position=%u kind=%s entry=%s repetitions=%u warmups=%u cycles=%lu ticks=%lu enabled=%lu running=%lu base_cycles=%lu base_ticks=%lu base_enabled=%lu base_running=%lu matched=1\n",group_order,group_order_position,load,load_position,c,cohort_position,d,pattern,trial,order,order_position,position,kind?"native":"bpf",names[form],repetitions,warmups,s.cycles,s.ticks,s.enabled,s.running,b.cycles,b.ticks,b.enabled,b.running);
              }
            }
          }
        }
      }
    }
  }
  close(perf);for(auto *object:objects)bpf_object__close(object);
  std::string summary="{\"rc\":0,\"stage\":\"bpf-private-continuation-heavy-batches\",\"admitted\":15,\"correct_batches\":"+std::to_string(bpf_checks)+",\"native_batches\":"+std::to_string(native_checks)+",\"timing_samples\":"+std::to_string(timed)+"}\n";
  writeFile(prefix+".json",summary.data(),summary.size());
  const char *done="scoped private continuation checks and timings complete\n";writeFile(prefix+".verifier",done,strlen(done));return 0;
}
