// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_slots.h"
#include <cassert>
#include <iostream>
#include <limits>
#include <sys/mman.h>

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
  // Core text and module/BPF execmem occupy one rel32 kernel window. Check
  // both directions at its extremes, for entry jumps and caller operands.
  for(unsigned long source:{0xffffffff80000000UL,0xfffffffffefffff0UL})
   for(unsigned long target:{0xffffffff80000000UL,0xfffffffffefffff0UL}) {
    unsigned char code[5];entry_native_jump(source,target,code);
    int32_t displacement;std::memcpy(&displacement,code+1,4);
    assert(source+5+static_cast<long>(displacement)==target);
    entry_native_slot slot{};slot.ip=source;slot.target[0]=target;
    slot.displacement_size=4;
    assert(entry_native_instruction(&slot,1,code));
    std::memcpy(&displacement,code,4);
    assert(source+4+static_cast<long>(displacement)==target);++controls;
   }
  // Execute both edges of real conditional tail calls. The allocator crash
  // came from rewriting a six-byte JE as a five-byte unconditional JMP.
  // The same displacement-only publication covers prefixes and rel8 loops.
  {
   auto *text=static_cast<unsigned char *>(mmap(nullptr,4096,
     PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
   assert(text!=MAP_FAILED);
   // The PLT uses the same branch emitter. Execute a near encoding and
   // an absolute encoding selected at a distant synthetic source address.
   // The latter is position independent because its target is a literal.
   text[256]=0xb8;unsigned answer=83;std::memcpy(text+257,&answer,4);text[261]=0xc3;
   auto address=reinterpret_cast<unsigned long>(text);
   auto target=reinterpret_cast<unsigned long>(text+256);
   unsigned char branch[15];
   assert(entry_native_branch(address,target,branch)==5);
   std::memcpy(text,branch,5);
   assert(reinterpret_cast<int (*)()>(text)()==83);
   assert(entry_native_branch(target+(1UL<<33),target,branch)==15);
   std::memcpy(text,branch,15);
   assert(reinterpret_cast<int (*)()>(text)()==83);++controls;
   std::vector<std::vector<unsigned char>> prefixes;
   for(unsigned condition=0;condition<16;++condition)
    prefixes.push_back({0x85,0xff,0x0f,static_cast<unsigned char>(0x80+condition)});
   for(unsigned opcode=0xe0;opcode<=0xe3;++opcode)
    prefixes.push_back({0x48,0x89,0xf9,0x85,0xff,static_cast<unsigned char>(opcode)});
   prefixes.push_back({0x48,0x89,0xf9,0x85,0xff,0x67,0xe3});
   for(const auto &prefix:prefixes) {
    std::memset(text,0xcc,4096);
    std::memcpy(text,prefix.data(),prefix.size());
    unsigned width=prefix[2]==0x0f ? 4 : 1;
    unsigned end=prefix.size()+width;
    for(auto [offset,value]:{std::pair{end,31u},std::pair{64u,17u},
                            std::pair{96u,41u},std::pair{128u,59u}}) {
     text[offset]=0xb8;std::memcpy(text+offset+1,&value,4);text[offset+5]=0xc3;
    }
    entry_native_slot slot{};slot.ip=reinterpret_cast<unsigned long>(text+prefix.size());
    slot.original=reinterpret_cast<unsigned long>(text+64);
    slot.target[0]=reinterpret_cast<unsigned long>(text+96);
    slot.target[1]=reinterpret_cast<unsigned long>(text+128);
    slot.displacement_size=width;
    unsigned char displacement[5];
    assert(entry_native_instruction(&slot,0,displacement));
    std::memcpy(text+prefix.size(),displacement,width);
    std::vector<unsigned char> original(text,text+4096);
    auto execute=reinterpret_cast<int (*)(long)>(text);
    std::vector<int> expected;
    for(long value:{-2L,0L,1L,2L,0x100000000L})expected.push_back(execute(value));
    for(unsigned generation:{1u,2u,0u}) {
     assert(entry_native_instruction(&slot,generation,displacement));
     std::memcpy(text+prefix.size(),displacement,width);
     unsigned index=0;
     for(long value:{-2L,0L,1L,2L,0x100000000L}) {
      int result=expected[index++];
      if(result==17 && generation)result=generation==1 ? 41 : 59;
      assert(execute(value)==result);
     }
     assert(!std::memcmp(text,prefix.data(),prefix.size()));
     assert(!std::memcmp(text+end,original.data()+end,4096-end));
    }
    assert(!std::memcmp(text,original.data(),4096));++controls;
   }
   // Preserve the existing branch-range failure for a rel8 destination
   // which cannot be encoded; no instruction is expanded or overwritten.
   entry_native_slot slot{};slot.ip=0x1000;slot.displacement_size=1;
   unsigned char displacement[5];
   for(long distance:{-128L,127L}) {
    slot.target[0]=slot.ip+1+distance;
    assert(entry_native_instruction(&slot,1,displacement));
    assert(static_cast<signed char>(displacement[0])==distance);
   }
   for(long distance:{-129L,128L}) {
    slot.target[0]=slot.ip+1+distance;
    assert(!entry_native_instruction(&slot,1,displacement));
   }
   // External entry replacement leaves an unpadded body's rel8 backedge
   // in its original body. Patching that byte to the remote destination
   // used to abort an otherwise valid whole transaction with ERANGE.
   std::memset(text,0xcc,4096);
   const unsigned char body[]={0x85,0xff,0x74,0x04,0xff,0xcf,0x75,0xf8,
                               0xb8,0x11,0,0,0,0xc3};
   std::memcpy(text+64,body,sizeof(body));
   text[0]=0xe9;
   unsigned value=41;text[512]=0xb8;std::memcpy(text+513,&value,4);text[517]=0xc3;
   entry_native_slot incoming{};
   incoming.ip=reinterpret_cast<unsigned long>(text+1);
   incoming.displacement_size=4;
   incoming.original=reinterpret_cast<unsigned long>(text+64);
   incoming.target[0]=reinterpret_cast<unsigned long>(text+512);
   assert(entry_native_external_range(reinterpret_cast<unsigned long>(text),5,incoming.original));
   for(unsigned long begin:{incoming.original,incoming.original-1})
    assert(!entry_native_external_range(begin,sizeof(body)+1,incoming.original));
   assert(entry_native_external_range(incoming.original+sizeof(body),5,incoming.original));
   auto external=reinterpret_cast<int (*)(long)>(text);
   auto original_body=reinterpret_cast<int (*)(long)>(text+64);
   for(unsigned generation:{0u,1u,0u}) {
    assert(entry_native_instruction(&incoming,generation,displacement));
    std::memcpy(text+1,displacement,4);
    for(long count:{0L,1L,4L}) {
     assert(external(count)==(generation?41:17));
     assert(original_body(count)==17);
    }
    assert(!std::memcmp(text+64,body,sizeof(body)));
   }
   ++controls;
   assert(munmap(text,4096)==0);++controls;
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
