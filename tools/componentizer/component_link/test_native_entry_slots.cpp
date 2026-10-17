// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_slots.h"
#include <cassert>
#include <iostream>
#include <limits>

using namespace ebpfos::component_link;
struct Region {
  uint64_t address;
  std::vector<unsigned char> data;
  NativeEntryRegion kind;
};
struct Fixture {
  std::map<std::string,std::vector<NativeEntryGlobal>> globals{
    {"ebpfos_native_entry_functions",{{0x1000,8}}},
    {"ebpfos_native_entry_function_count",{{0x1010,4}}}};
  std::vector<Region> regions{{0x1000,{0,0x20,0,0,0,0,0,0},NativeEntryRegion::Constant},
    {0x1010,{1,0,0,0},NativeEntryRegion::Constant},
    {0x2000,{0,0x30,0,0,0,0,0,0},NativeEntryRegion::Constant},
    {0x3000,{0xf3,0x0f,0x1e,0xfa,0x0f,0x1f,0x44,0,8},NativeEntryRegion::Text}};
  unsigned copies=0;
  std::set<uint64_t> run() {
    return reservedNativeEntries(globals,[&](uint64_t address,void *to,uint64_t size,NativeEntryRegion kind){
      for(auto &r:regions)if(r.kind==kind && address>=r.address &&
        address-r.address<=r.data.size() && size<=r.data.size()-(address-r.address)) {
        if(to){++copies;std::memcpy(to,r.data.data()+address-r.address,size);}
        return true;
      }
      return false;
    });
  }
};
int main() {
  unsigned controls=0;
  auto refuse=[&](Fixture f){bool rejected=false;try{f.run();}catch(const std::runtime_error &){rejected=true;}assert(rejected);++controls;};
  {Fixture f;assert(f.run()==std::set<uint64_t>{0x3004});++controls;}
  {Fixture f;f.globals.clear();assert(f.run().empty() && f.copies==0);++controls;}
  {Fixture f;f.regions[1].data[0]=0;f.regions[2].data.clear();assert(f.run().empty());++controls;}
  {Fixture f;f.globals.erase("ebpfos_native_entry_function_count");refuse(f);}
  {Fixture f;f.globals.erase("ebpfos_native_entry_functions");refuse(f);}
  {Fixture f;f.globals.begin()->second[0].size=8;refuse(f);}
  {Fixture f;f.regions[2].data.resize(7);refuse(f);}
  {Fixture f;f.regions[1].data.assign(4,0xff);refuse(f);}
  {Fixture f;f.regions[0].kind=NativeEntryRegion::Text;refuse(f);}
  {Fixture f;f.regions[3].kind=NativeEntryRegion::Constant;refuse(f);}
  {Fixture f;f.regions[3].data[0]=0x90;refuse(f);}
  {Fixture f;f.regions[3].data[8]=0;refuse(f);}
  {Fixture f;f.regions[3].data.resize(8);refuse(f);}
  {Fixture f;f.regions[2].data.assign(8,0xff);refuse(f);}
  // Membership is a set. Repeated entries neither create authority nor add
  // sites; L1's ordinary membership scan has the same behavior.
  {Fixture f;f.regions[1].data[0]=2;auto a=f.regions[2].data;f.regions[2].data.insert(f.regions[2].data.end(),a.begin(),a.end());assert(f.run()==std::set<uint64_t>{0x3004});++controls;}
  std::cout<<"native entry reservation reader: "<<controls<<" controls passed\n";
}
