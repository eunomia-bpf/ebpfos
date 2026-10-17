// SPDX-License-Identifier: GPL-2.0-only
#include "written_object_fields.h"
#include "source_integer_bounds.h"
#include "llvm/Support/raw_ostream.h"
#include <cassert>
#include <fstream>
int main(int argc,char **argv) {
  assert(argc==2);auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  assert(!btf__set_pointer_size(data,8));
  int word=btf__add_int(data,"word",8,0),small=btf__add_int(data,"small",4,0);
  int pointer=btf__add_ptr(data,word);
  int pair=btf__add_struct(data,"pair",24);
  assert(!btf__add_field(data,"p",pointer,0,0));
  assert(!btf__add_field(data,"n",word,64,0));
  assert(!btf__add_field(data,"small",small,128,0));
  int array=btf__add_array(data,small,pair,100000000);
  int overlay=btf__add_union(data,"overlay",8);
  assert(!btf__add_field(data,"p",pointer,0,0));assert(!btf__add_field(data,"n",word,0,0));
  int mixed=btf__add_struct(data,"mixed",16);
  assert(!btf__add_field(data,"n",word,0,0));assert(!btf__add_field(data,"u",overlay,64,0));
  int packed=btf__add_struct(data,"packed",4);assert(!btf__add_field(data,"bit",small,0,1));
  unsigned bytes;auto *raw=btf__raw_data(data,&bytes);assert(raw);
  std::ofstream file(argv[1],std::ios::binary);file.write((const char*)raw,bytes);file.close();
  ebpfos::BTF image(argv[1]);assert(image.data);unsigned checks=0;
  auto check=[&](unsigned root,uint64_t offset,uint64_t extent,bool expected,unsigned count) {
    std::vector<ebpfos::WrittenObjectField> fields;
    bool valid=ebpfos::writtenObjectFields(image,root,offset,extent,[&](auto field){fields.push_back(field);});
    assert(valid==expected && fields.size()==count);++checks;return fields;
  };
  check(pair,0,24,true,3);check(pair,16,8,true,1);check(pair,20,4,true,0);
  auto part=check(pair,2,3,true,1);assert(part[0].pointer && part[0].offset==0 && part[0].bytes==8 && part[0].writtenOffset==2 && part[0].writtenBytes==3);
  check(pair,23,2,false,0);check(pair,24,0,true,0);
  check(overlay,0,8,false,0);check(mixed,0,16,false,0);check(packed,0,4,false,0);
  check(array,0,2400000000ULL,true,3);check(array,2,2399999995ULL,true,9);
  check(array,2400000000ULL,1,false,0);
  uint64_t fill=0x0101010101010101ULL;
  uint64_t bound=ebpfos::bytewiseMaximumJoin(512,fill),maximum=0;
  for(unsigned mask=0;mask<256;++mask) {
    uint64_t value=512;
    for(unsigned i=0;i<8;++i)if(mask&(1u<<i))
      value=(value&~(uint64_t(255)<<(i*8)))|(uint64_t(1)<<(i*8));
    assert(value<=bound);maximum=std::max(maximum,value);
  }
  assert(maximum==bound && bound==0x0101010101010201ULL && bound>fill);
  uint64_t cases=0;
  for(uint64_t upper:{0,3,255,256,511,512,1023})for(unsigned byte=0;byte<256;++byte) {
    uint64_t pattern=byte|(uint64_t(byte)<<8);
    uint64_t limit=ebpfos::bytewiseMaximumJoin(ebpfos::unsignedByteMaximum(upper),pattern);
    for(uint64_t old=0;old<=upper;++old)for(unsigned mask=0;mask<4;++mask) {
      uint64_t value=old;
      for(unsigned i=0;i<2;++i)if(mask&(1u<<i))
        value=(value&~(uint64_t(255)<<(i*8)))|(uint64_t(byte)<<(i*8));
      assert(value<=limit);++cases;
    }
  }
  llvm::outs()<<"WRITTEN_OBJECT_FIELD_CONTROLS "<<checks<<" BYTE_BOUND_CONTROLS 2 intermediate_patterns="<<256+cases<<'\n';btf__free(data);
}
