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
  {Fixture f;f.regions[3].kind=NativeEntryRegion::Constant;assert(f.run().empty());++controls;}
  {Fixture f;f.regions[3].data[0]=0x90;assert(f.run().empty());++controls;}
  {Fixture f;f.regions[3].data[8]=0;assert(f.run().empty());++controls;}
  {Fixture f;f.regions[3].data.resize(8);assert(f.run().empty());++controls;}
  // The original encoding comes from immutable metadata, not the jump
  // currently installed in a reserved slot.
  {Fixture f;
   f.globals["ebpfos_native_entry_offsets"]={{0x1020,8}};
   f.regions.push_back({0x1020,{0,0x40,0,0,0,0,0,0},NativeEntryRegion::Constant});
   f.regions.push_back({0x4000,{4|ENTRY_NATIVE_CANONICAL_NOP},NativeEntryRegion::Constant});
   f.regions[3].data[8]=0;
   assert(f.run()==std::set<uint64_t>{0x3004});++controls;
   f.regions[3].data[8]=8;assert(f.run().empty());++controls;
  }
  for(bool canonical:{false,true}) {
   entry_native_slot slot{};slot.ip=0x1000;slot.target[0]=0x2000;slot.target[1]=0x3000;
   slot.canonical_nop=canonical;
   unsigned char code[5];
   assert(entry_native_instruction(&slot,0,code));
   assert(!std::memcmp(code,canonical?entry_native_emulation:entry_native_nop,5));
   for(unsigned generation:{1u,2u}) {
    assert(entry_native_instruction(&slot,generation,code));assert(code[0]==0xe9);
   }
   assert(entry_native_instruction(&slot,0,code));
   assert(!std::memcmp(code,canonical?entry_native_emulation:entry_native_nop,5));++controls;
  }
  {Fixture f;f.regions[2].data.assign(8,0xff);assert(f.run().empty());++controls;}
  // A body with no patch instruction cannot invalidate a different body.
  {Fixture f;
   f.regions[1].data[0]=2;
   const unsigned char other[]={0,0x50,0,0,0,0,0,0};
   f.regions[2].data.insert(f.regions[2].data.end(),other,other+8);
   f.regions.push_back({0x5000,{0xc3},NativeEntryRegion::Text});
   assert(f.run()==std::set<uint64_t>{0x3004});++controls;
  }
  // Membership is a set. Repeated entries neither create authority nor add
  // sites; L1's ordinary membership scan has the same behavior.
  {Fixture f;f.regions[1].data[0]=2;auto a=f.regions[2].data;f.regions[2].data.insert(f.regions[2].data.end(),a.begin(),a.end());assert(f.run()==std::set<uint64_t>{0x3004});++controls;}
  std::cout<<"native entry reservation reader: "<<controls<<" controls passed\n";
}
