// SPDX-License-Identifier: GPL-2.0-only
#include "field_authority.h"
#include <cassert>
#include <iostream>

int main(){
 auto *types=btf__new_empty();int word=btf__add_int(types,"long long",8,BTF_INT_SIGNED),small=btf__add_int(types,"int",4,BTF_INT_SIGNED);
 int file=btf__add_struct(types,"file",160);assert(file>0);assert(!btf__add_field(types,"flags",small,40*8,0));assert(!btf__add_field(types,"position",word,104*8,0));
 int pointer=btf__add_ptr(types,file),proto=btf__add_func_proto(types,word);assert(!btf__add_func_param(types,"file",pointer));assert(!btf__add_func_param(types,"offset",word));int function=btf__add_func(types,"seek",BTF_FUNC_GLOBAL,proto);assert(function>0);
 auto source=llvm::json::parse(R"json({"complete":true,"comparison":"shared-state","definitions":{"$entry":{"blocks":[{"events":[{"kind":"write","volatile":false,"order":"0:scope=","type":"i64","address":"field(arg0:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:104:inbounds)"}]}]}}})json");assert(source);
 auto rows=ebpfos::effects::originalFieldAuthority(*source,types,function,"compiled");assert(rows.size()==1&&rows[0].btf_id==unsigned(file)&&rows[0].offset==104&&rows[0].size==8);
 unsigned controls=1;
 auto invalid=[&](const char *key,llvm::json::Value value){auto copy=*source;auto *block=(*copy.getAsObject()->getObject("definitions")->getObject("$entry")->getArray("blocks"))[0].getAsObject();auto *event=(*block->getArray("events"))[0].getAsObject();(*event)[key]=std::move(value);bool refused=false;try{ebpfos::effects::originalFieldAuthority(copy,types,function,"compiled");}catch(const std::runtime_error &){refused=true;}assert(refused);++controls;};
 invalid("volatile",true);invalid("order","5:scope=");invalid("type","ptr");invalid("type","i32");
 invalid("address","field(arg0:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:40:inbounds)");
 invalid("address","field(arg1:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:104:inbounds)");
 invalid("address","field(arg4:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:104:inbounds)");
 invalid("address","field(arg0:%struct.other = type { ptr, i64 }:104:inbounds)");
 invalid("address","field(arg0:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:-8:inbounds)");
 invalid("address","field(arg0:%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:arg1:inbounds)");
 invalid("address","field(load(arg0):%struct.file = type { [40 x i8], i32, [60 x i8], i64, [48 x i8] }:104:inbounds)");
 auto incomplete=*source;(*incomplete.getAsObject())["complete"]=false;bool refused=false;try{ebpfos::effects::originalFieldAuthority(incomplete,types,function,"compiled");}catch(const std::runtime_error &){refused=true;}assert(refused);++controls;
 btf__free(types);std::cout<<"{\"controls\":"<<controls<<",\"passed\":true}\n";
}
