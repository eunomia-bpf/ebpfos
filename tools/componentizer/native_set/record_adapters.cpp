// SPDX-License-Identifier: GPL-2.0-only
// One image-driven logical C adapter for every declared native boundary.
// Generated source is an input to ABI/layout checking, not registration proof.
#include "../btf_image.h"
#include "declarations.h"
#include "llvm/Support/JSON.h"
#include <cstdarg>
#include <cstdio>
#include <fstream>
#include <memory>
using namespace llvm;
namespace {
struct Generator {
  ebpfos::BTF &image;
  std::string declarations;
  btf_dump *dump;
  explicit Generator(ebpfos::BTF &image):image(image) {
    dump=btf_dump__new(image.data,[](void *context,const char *format,va_list args) {
      auto &output=*static_cast<std::string *>(context);va_list copy;va_copy(copy,args);
      int size=vsnprintf(nullptr,0,format,copy);va_end(copy);
      if(size<0)report_fatal_error("cannot format BTF declaration");
      std::vector<char> text(size+1);vsnprintf(text.data(),text.size(),format,args);
      output.append(text.data(),size);
    },&declarations,nullptr);
    if(libbpf_get_error(dump))report_fatal_error("cannot create BTF declaration emitter");
  }
  ~Generator(){btf_dump__free(dump);}
  std::string declaration(unsigned id,const std::string &name) {
    size_t start=declarations.size();btf_dump_emit_type_decl_opts opts{};
    opts.sz=sizeof(opts);opts.field_name=name.c_str();
    if(btf_dump__emit_type_decl(dump,id,&opts))report_fatal_error("cannot emit BTF type declaration");
    std::string text=declarations.substr(start);declarations.resize(start);return text;
  }
  bool value(unsigned id,std::set<unsigned> &active,unsigned &pointers,std::string &reason) {
    if(!id){reason="void or variadic value slot";return false;}
    auto *type=image.type(id);if(!type){reason="missing value type";return false;}
    if(btf_is_type_tag(type) || btf_is_typedef(type) || btf_is_const(type) ||
        btf_is_volatile(type) || btf_is_restrict(type))return value(type->type,active,pointers,reason);
    if(btf_is_ptr(type)) {
      ++pointers;
      // Keep a complete immediate pointee when the image provides one. The
      // dumper otherwise needs only a forward declaration for a pointer.
      unsigned pointee=image.strip(type->type);auto *target=image.type(pointee);
      if(target && (btf_is_struct(target) || btf_is_union(target)) &&
          btf_dump__dump_type(dump,pointee)){reason="cannot emit pointee record";return false;}
      return true;
    }
    if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) {
      if(!type->size || type->size>8){reason="non-register integer width";return false;}
      return true;
    }
    if(!active.insert(id).second){reason="recursive value record";return false;}
    bool valid=true;
    if(btf_is_array(type)) {
      auto *array=btf_array(type);
      if(!array->nelems){reason="incomplete array value";valid=false;}
      else valid=value(array->type,active,pointers,reason);
    } else if(btf_is_struct(type) || btf_is_union(type)) {
      if(!type->size){reason="incomplete record value";valid=false;}
      else for(unsigned i=0;i<btf_vlen(type) && valid;++i)
        valid=value(btf_members(type)[i].type,active,pointers,reason);
    } else {reason="unsupported C value kind";valid=false;}
    active.erase(id);return valid;
  }
};
std::string quote(StringRef value) {return formatv("{0}",json::Value(value.str())).str();}
std::string integerDeclarations(const ebpfos::BTF &image) {
  // BTF permits arbitrary names on INT records. Unlike a TYPEDEF, the C
  // dumper prints that name without defining it. Reify identifier names from
  // their encoding/width; ordinary C keyword spellings need no declaration.
  std::set<std::string> keywords={"char","int","short","long","signed","unsigned","_Bool","__int128"};
  std::map<std::string,std::string> aliases;
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *type=image.type(id);if(!btf_is_int(type))continue;
    std::string name=image.name(id);
    if(name.empty() || keywords.count(name) || !(std::isalpha(static_cast<unsigned char>(name[0])) || name[0]=='_') ||
        llvm::any_of(name,[](char c){return !(std::isalnum(static_cast<unsigned char>(c)) || c=='_');}))continue;
    std::string spelling;
    if(btf_int_encoding(type)&BTF_INT_BOOL)spelling="_Bool";
    else {
      switch(type->size){case 1:spelling="char";break;case 2:spelling="short";break;
      case 4:spelling="int";break;case 8:spelling="long long";break;case 16:spelling="__int128";break;
      default:report_fatal_error("unsupported named BTF integer size");}
      spelling=((btf_int_encoding(type)&BTF_INT_SIGNED)?"signed ":"unsigned ")+spelling;
    }
    auto [found,inserted]=aliases.emplace(name,spelling);
    if(!inserted && found->second!=spelling)report_fatal_error("ambiguous named BTF integer encoding");
  }
  std::string result;
  for(auto &[name,spelling]:aliases)result+="typedef "+spelling+" "+name+";\n";
  return result;
}
}
int main(int argc,char **argv) {
  if(argc!=5){errs()<<"usage: record-adapters IMAGE_BTF NATIVE_DEF OUTPUT_C MANIFEST_JSON\n";return 2;}
  ebpfos::BTF image(argv[1]);if(!image.data){errs()<<image.error<<'\n';return 1;}
  auto list=ebpfos::native_set::read(argv[2]);Generator generator(image);
  struct Entry {std::string native,symbol,record,body;unsigned id,prototype,pointers;};
  std::vector<Entry> entries;json::Array rows;
  for(auto &[native,registration]:list.entries) {
    json::Object row{{"native",native}};auto ids=image.find(BTF_KIND_FUNC,native);
    if(ids.size()!=1){row["status"]="refused";row["reason"]="no unique image FUNC";rows.push_back(std::move(row));continue;}
    unsigned id=ids[0],prototype=image.type(id)->type;auto *type=image.type(prototype);
    std::string reason;unsigned pointers=0;std::set<unsigned> active;
    if(!type || !btf_is_func_proto(type))reason="missing image FUNC_PROTO";
    if(reason.empty() && type->type)generator.value(type->type,active,pointers,reason);
    if(reason.empty())for(unsigned i=0;i<btf_vlen(type);++i)
      if(!generator.value(btf_params(type)[i].type,active,pointers,reason))break;
    // A top-level array is not an ordinary by-value C formal/result. Array
    // members inside complete records remain part of that record unchanged.
    if(reason.empty())for(unsigned i=0;i<=btf_vlen(type);++i) {
      unsigned value=i?btf_params(type)[i-1].type:type->type;
      auto *resolved=image.type(image.strip(value));
      if(resolved && btf_is_array(resolved)){reason="top-level array C value";break;}
    }
    if(!reason.empty()){row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    if(btf_dump__dump_type(generator.dump,prototype))return 1;
    std::string suffix=std::to_string(id),symbol="__ebpfos_record_call_"+suffix;
    std::string record="__ebpfos_call_record_"+suffix,target="__ebpfos_record_target_"+suffix;
    // One alias per BTF ID also gives anonymous records one C identity shared
    // by the target prototype and its record field.
    auto valueName=[](unsigned id){return "__ebpfos_value_"+std::to_string(id);};
    std::string body="extern "+(type->type?valueName(type->type):"void")+" "+target+"(";
    for(unsigned i=0;i<btf_vlen(type);++i){if(i)body+=", ";body+=valueName(btf_params(type)[i].type);}
    if(!btf_vlen(type))body+="void";
    body+=") __asm__("+quote(native)+");\n";
    body+="struct "+record+" {\n";
    for(unsigned i=0;i<btf_vlen(type);++i)
      body+="  "+valueName(btf_params(type)[i].type)+" arg"+std::to_string(i)+";\n";
    if(type->type)body+="  "+valueName(type->type)+" result;\n";
    // An ordinary void(void) target still receives a nonempty initialized
    // record. Its reserved byte has no authority or hidden argument meaning.
    if(!type->type && !btf_vlen(type))body+="  unsigned char reserved;\n";
    body+="};\n__attribute__((noinline,used)) void "+symbol+"(struct "+record+" *frame) {\n  ";
    if(type->type)body+="frame->result = ";
    body+=target+"(";
    for(unsigned i=0;i<btf_vlen(type);++i){if(i)body+=", ";body+="frame->arg"+std::to_string(i);}
    body+=");\n}\n";
    row["status"]="generated, ABI and verifier checks pending";
    row["function_id"]=id;row["prototype_id"]=prototype;
    row["arguments"]=btf_vlen(type);row["pointer_value_leaves"]=pointers;
    unsigned valueRecords=0;
    for(unsigned i=0;i<btf_vlen(type);++i) {
      auto *value=image.type(image.strip(btf_params(type)[i].type));
      valueRecords+=value && (btf_is_struct(value) || btf_is_union(value));
    }
    auto *result=image.type(image.strip(type->type));
    row["value_record_arguments"]=valueRecords;
    row["record_result"]=result && (btf_is_struct(result) || btf_is_union(result));
    row["adapter"]=symbol;row["record"]=record;
    row["pointer_record_checks_required"]=pointers!=0;
    entries.push_back({native,symbol,record,body,id,prototype,pointers});rows.push_back(std::move(row));
  }
  std::ofstream source(argv[3]);if(!source)return 1;
  source<<"/* Generated from matching image BTF; no registration is implied. */\n";
  source<<integerDeclarations(image);
  source<<generator.declarations;
  std::set<unsigned> values;
  for(auto &entry:entries) {
    auto *prototype=image.type(entry.prototype);
    if(prototype->type)values.insert(prototype->type);
    for(unsigned i=0;i<btf_vlen(prototype);++i)values.insert(btf_params(prototype)[i].type);
  }
  for(unsigned id:values) {
    auto size=btf__resolve_size(image.data,id);
    if(size<0)report_fatal_error("generated value has no complete BTF size");
    auto name="__ebpfos_value_"+std::to_string(id);
    source<<"typedef "+generator.declaration(id,name)+";\n";
    source<<"_Static_assert(sizeof("<<name<<") == "<<size<<", \"BTF value size\");\n";
  }
  for(auto &entry:entries)source<<entry.body;
  std::error_code error;raw_fd_ostream manifest(argv[4],error);if(error)return 1;
  manifest<<formatv("{0:2}\n",json::Value(json::Object{{"entries",std::move(rows)},
      {"generated",entries.size()},{"registered",0},{"verified",0}}));
}
