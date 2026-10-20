// SPDX-License-Identifier: GPL-2.0-only
// Read back native source results for the timing fixture's open_how recipe.
#include <array>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <string>
extern "C" int build_open_flags(const void *,void *);
int main(){
 const uint64_t flags[]={0,1,2,3,64,65,65536,2097152,4259840,2147483648ULL,1024,512,524288,1052672,131072,2048};
 std::ofstream table("/output/recipe.csv");table<<"seed,flags,mode,resolve,result,output_changed,output_hex\n";
 unsigned successes=0,errors=0,again=0,other=0,changed=0;
 for(unsigned i=0;i<4224;++i){uint32_t seed=i<128?(i<64?i:~(i-64)):uint32_t(i*2654435761U);uint64_t flag=flags[seed&15];std::array<uint64_t,3> how={flag,(flag&4194368)?uint64_t((seed>>4)&511):0,uint64_t((seed>>13)&127)};
  alignas(8)std::array<unsigned char,20> output;uint32_t word=(seed&3)?seed+1013904223U:seed;for(unsigned n=0;n<output.size();++n)output[n]=(word>>((n%4)*8))&255;auto before=output;
  int result=build_open_flags(how.data(),output.data());// Record source outcomes; an error whitelist had rejected legitimate EAGAIN.
  other+=result<0 && result!=-22 && result!=-11;again+=result==-11;successes+=result==0;errors+=result==-22;changed+=output!=before;
  table<<seed<<','<<how[0]<<','<<how[1]<<','<<how[2]<<','<<result<<','<<(output!=before)<<',';for(auto byte:output){char hex[3];snprintf(hex,sizeof(hex),"%02x",byte);table<<hex;}table<<'\n';
 }
 if(!successes || !errors || !changed)return 3;
 std::ofstream("/output/summary.csv")<<"cases,successes,EINVAL,EAGAIN,other_errors,changed_outputs\n4224,"<<successes<<','<<errors<<','<<again<<','<<other<<','<<changed<<'\n';
}
