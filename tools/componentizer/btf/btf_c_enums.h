// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <cstdarg>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
#include "llvm/Support/ErrorHandling.h"
namespace e2 {
struct CDeclarationPrinter {
 FILE *file;
 std::string *capture=nullptr;
 static void print(void *opaque,const char *format,va_list args) {
  auto &output=*static_cast<CDeclarationPrinter *>(opaque);
  if(!output.capture){vfprintf(output.file,format,args);return;}
  va_list copy;va_copy(copy,args);int count=vsnprintf(nullptr,0,format,copy);va_end(copy);
  if(count<0)llvm::report_fatal_error("cannot capture BTF declaration");
  std::vector<char> bytes(count+1);vsnprintf(bytes.data(),bytes.size(),format,args);
  output.capture->append(bytes.data(),count);
 }
};
// libbpf's mode(byte) spelling forces signed char even for an unsigned BTF
// enum. Preserve the actual width and signedness with a fixed underlying type.
// Query names through the same dumper so renamed duplicate tags stay distinct.
// Anonymous enum definitions retain libbpf's spelling and still face the
// ordinary logical-source and emitted-BTF compatibility checks.
inline void retainNamedEnumTypes(const btf *image,btf_dump *printer,
                                CDeclarationPrinter &output,const std::string &path) {
 fflush(output.file);
 std::ifstream input(path);std::string text((std::istreambuf_iterator<char>(input)),{});
 bool changed=false;
 for(unsigned id=1;id<btf__type_cnt(image);++id){
  auto *type=btf__type_by_id(image,id);
  if((!btf_is_enum(type)&&!btf_is_enum64(type)) || !type->name_off || !btf_vlen(type))continue;
  std::string declaration;output.capture=&declaration;
  btf_dump_emit_type_decl_opts options{};options.sz=sizeof(options);options.field_name="";
  int error=btf_dump__emit_type_decl(printer,id,&options);output.capture=nullptr;
  if(error)llvm::report_fatal_error("cannot describe named BTF enum");
  std::string needle=declaration+" {";auto at=text.find(needle);if(at==std::string::npos)continue;
  const char *base=nullptr;
  switch(type->size){
  case 1:base=btf_kflag(type)?"signed char":"unsigned char";break;
  case 2:base=btf_kflag(type)?"short":"unsigned short";break;
  case 4:base=btf_kflag(type)?"int":"unsigned int";break;
  case 8:base=btf_kflag(type)?"long long":"unsigned long long";break;
  default:llvm::report_fatal_error("unsupported BTF enum width");
  }
  text.insert(at+declaration.size(),std::string(" : ")+base);changed=true;
 }
 if(changed){
  if(fseek(output.file,0,SEEK_SET))llvm::report_fatal_error("cannot rewind BTF header");
  if(fwrite(text.data(),1,text.size(),output.file)!=text.size())llvm::report_fatal_error("cannot retain BTF enum types");
 }
}
}
