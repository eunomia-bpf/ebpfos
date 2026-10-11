// SPDX-License-Identifier: GPL-2.0-only
// Saved native oracle records are consumed; native cuts diagnose each return.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sched.h>
#include <string>
#include <sstream>
#include <fstream>
#define main prior_native_main
#ifdef PROTO_ZONE
#include "../zone-compiled-steps/native.cpp"
#else
#include "../xarray-compiled-steps/native.cpp"
#endif
#undef main
using Word=uint64_t;
static constexpr unsigned slots=STATE_SLOTS,fixtureBytes=
#ifdef PROTO_ZONE
1920;
#else
2376;
#endif
static std::vector<std::string> split(const std::string &line){std::vector<std::string> r;std::istringstream s(line);std::string v;while(std::getline(s,v,','))r.push_back(v);return r;}
int main(int argc,char **argv){
 if(argc!=3)return 2;unsigned q=atoi(argv[2]);if(q!=1&&q!=4&&q!=16)return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 2;
 std::vector<char> log(32*1024*1024);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);
 char path[128];snprintf(path,sizeof(path),"/output/%u.verifier",q);FILE *file=fopen(path,"w");if(!file)return 3;fwrite(log.data(),1,strnlen(log.data(),log.size()),file);fclose(file);
 snprintf(path,sizeof(path),"/output/%u.meta.json",q);file=fopen(path,"w");if(!file)return 3;
 if(rc){fprintf(file,"{\"rc\":%d,\"errno\":%d}\n",rc,errno);fclose(file);return 3;}
 auto *program=bpf_object__next_program(object,nullptr);int fd=bpf_program__fd(program),mapfd=-1;unsigned mapBytes=0;bpf_map *map;
 bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){mapfd=bpf_map__fd(map);mapBytes=bpf_map__value_size(map);}
 bpf_prog_info info={};unsigned infoBytes=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&infoBytes))return 3;
 fprintf(file,"{\"rc\":0,\"quantum\":%u,\"loaded_slots\":%u,\"jit_bytes\":%u,\"map_bytes\":%u}\n",q,info.xlated_prog_len/8,info.jited_prog_len,mapBytes);fclose(file);
 const unsigned words=2*slots+fixtureBytes/8+2;if(mapfd<0||mapBytes!=words*8||!info.jited_prog_len)return 4;
 std::ifstream reference("/oracle.csv");std::string line;if(!std::getline(reference,line))return 4;
 unsigned cases=0,errors=0;Word callsTotal=0,pendingTotal=0;uint32_t mapkey=0;
 puts("case,quantum,expected,answer,calls,pending,status_errors,state_errors,fixture_errors,result_errors,done_errors,invalid_errors,test_run_errors");
 while(std::getline(reference,line)){
  auto row=split(line);
#ifdef PROTO_ZONE
  if(stoul(row[5])!=q)continue;
  unsigned pattern=stoul(row[0]),order=stoul(row[1]),cls=stoul(row[2]),flags=stoul(row[3]),pair=stoul(row[4]);Word expected=stoull(row[6]);
  Fixture f;init(f,pattern);Word nativeBase=reinterpret_cast<Word>(&f);
  const int64_t pages[]={-1,128,4096,0};const Word marks[]={0,128,128,0};
  std::vector<Word> native(slots);native[0]=order;native[1]=marks[pair];native[2]=cls;native[3]=flags;native[4]=reinterpret_cast<Word>(f.zone);native[5]=pages[pair];
  auto step=q==1?saved_zone_1:q==4?saved_zone_4:saved_zone_16;
  std::vector<unsigned char> fixture(fixtureBytes);memcpy(fixture.data(),f.zone,1216);memcpy(fixture.data()+1216,f.nodes,704);
  auto relative=[&](Word value,Word &offset){if(value>=nativeBase&&value<nativeBase+fixtureBytes){offset=value-nativeBase;return true;}return false;};
  std::vector<unsigned> pointers;for(unsigned o=0;o<11;o++)for(unsigned mt=0;mt<4;mt++){pointers.push_back(192+o*72+mt*16);pointers.push_back(200+o*72+mt*16);}for(unsigned n=0;n<44;n++){pointers.push_back(1216+n*16);pointers.push_back(1224+n*16);}
#else
  if(stoul(row[5])!=q)continue;
  unsigned shape=stoul(row[0]),mark=stoul(row[1]),positioned=stoul(row[4]);Word start=stoull(row[2]),maximum=stoul(row[3])==0?start+65:stoul(row[3])==1?~Word(0):start?start-1:0,expected=stoull(row[6]);
  Fixture f(shape);Cursor cursor=f.start(start,positioned);std::vector<Word> native(slots);native[0]=maximum;native[1]=mark;
  auto step=q==1?saved_xarray_1:q==4?saved_xarray_4:saved_xarray_16;
  std::vector<unsigned char> fixture(fixtureBytes);memcpy(fixture.data(),&cursor,56);memcpy(fixture.data()+56,&f.xa,16);for(unsigned n=0;n<f.nodes.size();n++)memcpy(fixture.data()+72+n*576,f.nodes[n].get(),576);
  auto relative=[&](Word value,Word &offset){
   Word base=reinterpret_cast<Word>(&cursor);if(value>=base&&value<base+56){offset=value-base;return true;}
   base=reinterpret_cast<Word>(&f.xa);if(value>=base&&value<base+16){offset=56+value-base;return true;}
   for(unsigned n=0;n<f.nodes.size();n++){base=reinterpret_cast<Word>(f.nodes[n].get());if(value>=base&&value<base+576){offset=72+n*576+value-base;return true;}}return false;};
  std::vector<unsigned> pointers={0,24,32,40,48,64};for(unsigned n=0;n<4;n++){pointers.push_back(80+n*576);pointers.push_back(88+n*576);for(unsigned s=0;s<64;s++)pointers.push_back(112+n*576+s*8);}
#endif
  for(unsigned off:pointers){Word value,offset;memcpy(&value,fixture.data()+off,8);if(relative(value,offset)){value=(1ULL<<63)+offset;memcpy(fixture.data()+off,&value,8);}}
  std::vector<Word> image(words),output(words);std::copy(native.begin(),native.end(),image.begin());memcpy(image.data()+2*slots,fixture.data(),fixtureBytes);image.back()=1;
  unsigned index=0,calls=0,pending=0,statusErrors=0,stateErrors=0,fixtureErrors=0,resultErrors=0,doneErrors=0,invalidErrors=0,runErrors=0;Word status=0,kernelBase=0;
  auto execute=[&](){if(bpf_map_update_elem(mapfd,&mapkey,image.data(),BPF_ANY))++runErrors;LIBBPF_OPTS(bpf_test_run_opts,test);if(bpf_prog_test_run_opts(fd,&test)){if(!runErrors)fprintf(stderr,"test-run errno=%d\n",errno);++runErrors;}if(bpf_map_lookup_elem(mapfd,&mapkey,output.data()))++runErrors;return Word(test.retval);};
  while(!status&&calls<1024){
#ifdef PROTO_ZONE
   trace.clear();Word nativeStatus=step(native.data());
#else
   reads.clear();observedCursor=&cursor;Word nativeStatus=step(&cursor,native.data());
#endif
   status=execute();calls++;
   if(calls==1){
#ifdef PROTO_ZONE
    kernelBase=output[4];
#else
    kernelBase=output[2*slots]-56;
#endif
   }
   auto normalize=[&](Word value){Word off;return relative(value,off)?kernelBase+off:value;};
   statusErrors+=status!=nativeStatus;
   for(unsigned i=0;i<slots;i++)stateErrors+=output[index*slots+i]!=normalize(native[i]);
   stateErrors+=memcmp(output.data()+(1-index)*slots,image.data()+(1-index)*slots,slots*8)!=0;
   std::vector<unsigned char> expectedFixture(fixtureBytes);
#ifdef PROTO_ZONE
   memcpy(expectedFixture.data(),f.zone,1216);memcpy(expectedFixture.data()+1216,f.nodes,704);
#else
   memcpy(expectedFixture.data(),&cursor,56);memcpy(expectedFixture.data()+56,&f.xa,16);for(unsigned n=0;n<f.nodes.size();n++)memcpy(expectedFixture.data()+72+n*576,f.nodes[n].get(),576);
#endif
   for(unsigned off:pointers){Word value;memcpy(&value,expectedFixture.data()+off,8);value=normalize(value);memcpy(expectedFixture.data()+off,&value,8);}
   fixtureErrors+=memcmp(expectedFixture.data(),output.data()+2*slots,fixtureBytes)!=0;
   stateErrors+=output[words-2]!=index||output.back()!=0;image=output;
   if(!status){pending++;unsigned next=1-index;memcpy(image.data()+next*slots,image.data()+index*slots,slots*8);std::fill(image.begin()+index*slots,image.begin()+(index+1)*slots,0xa5a5a5a5a5a5a5a5ULL);index=next;image[words-2]=index;}
   if(statusErrors||stateErrors||fixtureErrors||runErrors)break;
  }
  Word answer=image[index*slots+
#ifdef PROTO_ZONE
  7
#else
  3
#endif
  ];resultErrors+=status!=1||answer!=expected;
  if(status==1&&!runErrors){Word again=execute();doneErrors+=again!=1||output!=image;
   image[index*slots+
#ifdef PROTO_ZONE
   6
#else
   2
#endif
   ]=99;again=execute();invalidErrors+=again!=2||output!=image;
  }
  errors+=statusErrors+stateErrors+fixtureErrors+resultErrors+doneErrors+invalidErrors+runErrors;cases++;callsTotal+=calls;pendingTotal+=pending;
  printf("%u,%u,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",cases,q,(unsigned long long)expected,(unsigned long long)answer,calls,pending,statusErrors,stateErrors,fixtureErrors,resultErrors,doneErrors,invalidErrors,runErrors);
 }
 fprintf(stderr,"q=%u cases=%u errors=%u calls=%llu pending=%llu\n",q,cases,errors,(unsigned long long)callsTotal,(unsigned long long)pendingTotal);bpf_object__close(object);return errors?5:0;
}
