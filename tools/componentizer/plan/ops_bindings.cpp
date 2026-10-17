// SPDX-License-Identifier: GPL-2.0-only
// Lower explicit typed export bindings to construction-time operations stores.
// This does not infer that an object owns its table or a reference to its view.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cctype>
#include <cstdarg>
#include <cstdio>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
static cl::opt<std::string> input("btf", cl::Required), record("record", cl::Required);
static cl::opt<std::string> output("out", cl::Required), report("report", cl::Required);
static cl::opt<std::string> ownerType("owner-type"), ownerTable("owner-table"), ownerView("owner-view");
static cl::list<std::string> requests("bind", cl::OneOrMore, cl::desc("member=native_function"));
static bool identifier(StringRef text) {
  if (text.empty() || !(std::isalpha((unsigned char)text[0]) || text[0]=='_')) return false;
  for (char c:text) if (!(std::isalnum((unsigned char)c) || c=='_')) return false;
  return true;
}
static unsigned unique(btf *types, const std::string &name, unsigned kind) {
  unsigned found=0;
  for (unsigned id=1; id<btf__type_cnt(types); ++id) {
    auto *type=btf__type_by_id(types,id);
    if (btf_kind(type)!=kind || name!=btf__name_by_offset(types,type->name_off)) continue;
    if (found) return 0;
    found=id;
  }
  return found;
}
static unsigned resolve(btf *types, unsigned id) {
  std::set<unsigned> seen;
  while (id && seen.insert(id).second) {
    auto *type=btf__type_by_id(types,id);
    if (!type) return 0;
    if (!(btf_is_mod(type) || btf_is_typedef(type) || btf_is_type_tag(type))) return id;
    // A type tag can carry a contract; do not erase it for compatibility.
    if (btf_is_type_tag(type)) return id;
    id=type->type;
  }
  return 0;
}
struct Binding { std::string member, function; unsigned offset, native, prototype; };
static void print(void *context, const char *format, va_list arguments) {
  va_list copy; va_copy(copy,arguments);
  int size=vsnprintf(nullptr,0,format,copy); va_end(copy);
  if (size<0) return;
  std::vector<char> buffer(size+1); vsnprintf(buffer.data(),buffer.size(),format,arguments);
  static_cast<std::string *>(context)->append(buffer.data(),size);
}
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  auto fail=[](const Twine &message) { errs()<<"ops-bindings: "<<message<<'\n'; return 1; };
  if (!identifier(record)) return fail("invalid record identifier");
  bool owned=!ownerType.empty()||!ownerTable.empty()||!ownerView.empty();
  if (owned&&(!identifier(ownerType)||!identifier(ownerTable)||!identifier(ownerView)||ownerTable==ownerView))
    return fail("owner-type/table/view require distinct valid field identifiers");
  btf *types=btf__parse(input.c_str(),nullptr);
  if (libbpf_get_error(types)) return fail("cannot read BTF");
  struct Guard { btf *types; ~Guard(){btf__free(types);} } guard{types};
  unsigned id=unique(types,record,BTF_KIND_STRUCT);
  if (!id) return fail("missing or ambiguous record");
  auto *table=btf__type_by_id(types,id);
  unsigned pointer=btf__pointer_size(types);
  if (!pointer) return fail("BTF pointer width is unknown; supply an ELF image");
  std::set<std::string> selected;
  std::vector<Binding> bindings;
  for (StringRef request:requests) {
    auto parts=request.split('=');
    if (!identifier(parts.first) || !identifier(parts.second)) return fail("expected member=function");
    if (!selected.insert(parts.first.str()).second) return fail("duplicate member");
    unsigned index=0, matches=0;
    for (unsigned i=0; i<btf_vlen(table); ++i)
      if (parts.first==btf__name_by_offset(types,btf_members(table)[i].name_off)) {index=i; ++matches;}
    if (matches!=1) return fail("missing or ambiguous direct member");
    unsigned bits=btf_member_bit_offset(table,index);
    if (btf_member_bitfield_size(table,index) || bits%8 || bits/8>table->size ||
        pointer>table->size-bits/8) return fail("member is not a complete pointer slot");
    for (auto &binding:bindings)
      if (bits/8<binding.offset+pointer && binding.offset<bits/8+pointer)
        return fail("overlapping binding slots");
    unsigned member=resolve(types,btf_members(table)[index].type);
    auto *slot=btf__type_by_id(types,member);
    if (!slot || !btf_is_ptr(slot)) return fail("member is not a function pointer");
    unsigned prototype=resolve(types,slot->type);
    auto *signature=btf__type_by_id(types,prototype);
    if (!signature || !btf_is_func_proto(signature)) return fail("member is not a function pointer");
    unsigned native=unique(types,parts.second.str(),BTF_KIND_FUNC);
    if (!native) return fail("missing or ambiguous native function");
    // Both originate in the SAME image. Parameter names do not participate in
    // C function types, but complete return/parameter type IDs do. Do not erase
    // pointee layouts, qualifiers or tags, or compare only register widths.
    auto *function=btf__type_by_id(types,btf__type_by_id(types,native)->type);
    if (!function || !btf_is_func_proto(function) || signature->type!=function->type ||
        btf_vlen(signature)!=btf_vlen(function)) return fail("function prototype differs from member");
    for (unsigned i=0; i<btf_vlen(signature); ++i) {
      if (btf_params(signature)[i].type!=btf_params(function)[i].type)
        return fail("function parameter type differs from member");
      if (!btf_params(function)[i].type) return fail("variadic operations are unsupported");
      StringRef name=btf__name_by_offset(types,btf_params(function)[i].name_off);
      if (name.contains("__")) return fail("parameter-name argument contract needs caller evidence");
    }
    for (unsigned tag=1; tag<btf__type_cnt(types); ++tag) {
      auto *type=btf__type_by_id(types,tag);
      if (btf_is_decl_tag(type) && type->type==native && btf_decl_tag(type)->component_idx>=0)
        return fail("argument declaration contract needs caller evidence");
    }
    bindings.push_back({parts.first.str(),parts.second.str(),bits/8,native,prototype});
  }
  std::string code;
  raw_string_ostream out(code);
  out<<"/* Generated by the C++ BTF operations binding compiler. The including\n"
       " * translation unit supplies record, view, error and memory definitions. */\n#pragma once\n";
  out<<"static_assert(sizeof(struct "<<record<<")=="<<table->size<<");\n";
  out<<"enum { ebpfos_operations_bound_slots = "<<bindings.size()<<",\n"
       " ebpfos_operations_preserved_bytes = "<<table->size-bindings.size()*pointer<<" };\n";
  json::Array rows;
  for (unsigned i=0; i<bindings.size(); ++i) {
    auto &b=bindings[i];
    out<<"static_assert(offsetof(struct "<<record<<", "<<b.member<<")=="<<b.offset<<");\n"
       <<"static_assert(sizeof(((struct "<<record<<" *)0)->"<<b.member<<")=="<<pointer<<");\n";
    // Also check the compiler's consumed C header, not just byte offsets.
    std::string declaration, name="ebpfos_bound_slot_"+std::to_string(i);
    auto *dump=btf_dump__new(types,print,&declaration,nullptr);
    if (libbpf_get_error(dump)) return fail("cannot create BTF type dumper");
    btf_dump_emit_type_decl_opts options={}; options.sz=sizeof(options); options.field_name=name.c_str();
    unsigned member=0;
    for (unsigned j=0; j<btf_vlen(table); ++j)
      if (b.member==btf__name_by_offset(types,btf_members(table)[j].name_off)) member=btf_members(table)[j].type;
    int emitted=btf_dump__emit_type_decl(dump,member,&options); btf_dump__free(dump);
    if (emitted) return fail("cannot emit slot type");
    out<<"typedef "<<declaration<<";\nstatic_assert(__builtin_types_compatible_p(\n"
         " __typeof__(((struct "<<record<<" *)0)->"<<b.member<<"), "<<name<<"));\n";
    rows.push_back(json::Object{{"record",record.getValue()},{"record_bytes",table->size},
      {"member",b.member},{"byte_offset",b.offset},{"pointer_bytes",pointer},
      {"native_function",b.function},{"native_btf_id",b.native},{"prototype_btf_id",b.prototype}});
  }
  out<<"/* Caller retains the immutable view and keeps output unpublished until\n"
       " * success. No object lifetime or ownership is inferred by this code. */\n"
       "static inline int ebpfos_bind_operations(struct "<<record<<" *output,\n"
       " const struct "<<record<<" *original, const struct ebpfos_function_view *view)\n{\n"
       " struct "<<record<<" next;\n"
       " const struct ebpfos_function_view_member *member;\n"
       " memcpy(&next, original, sizeof(next));\n";
  for (auto &b:bindings)
    out<<" member = ebpfos_function_view_find(view, "<<b.native<<");\n"
         " if (IS_ERR(member)) return PTR_ERR(member);\n"
         " next."<<b.member<<" = (__typeof__(next."<<b.member<<"))member->binding.address;\n";
  out<<" memcpy(output, &next, sizeof(next));\n return 0;\n}\n";
  if (owned) {
    out<<"/* The owner is unpublished until prepare succeeds. Release only after\n"
         " * its ordinary object references exclude every operations caller. */\n"
       <<"static_assert(__builtin_types_compatible_p(__typeof__(((struct "<<ownerType
       <<" *)0)->"<<ownerTable<<"), struct "<<record<<"));\n"
       <<"static_assert(__builtin_types_compatible_p(__typeof__(((struct "<<ownerType
       <<" *)0)->"<<ownerView<<"), struct file *));\n"
       <<"static_assert(offsetof(struct "<<ownerType<<", "<<ownerView<<") + sizeof(struct file *)\n"
       <<" <= offsetof(struct "<<ownerType<<", "<<ownerTable<<") ||\n"
       <<" offsetof(struct "<<ownerType<<", "<<ownerTable<<") + sizeof(struct "<<record<<")\n"
       <<" <= offsetof(struct "<<ownerType<<", "<<ownerView<<"));\n"
       <<"static inline int ebpfos_prepare_owned_operations(struct "<<ownerType<<" *owner,\n"
       <<" const struct "<<record<<" *original, unsigned descriptor)\n{\n"
       <<" struct file *lease = ebpfos_function_view_get(descriptor);\n"
       <<" struct "<<record<<" next;\n int error;\n"
         " if (IS_ERR(lease)) return PTR_ERR(lease);\n"
         " error = ebpfos_bind_operations(&next, original, ebpfos_function_view_data(lease));\n"
         " if (error) { fput(lease); return error; }\n"
       <<" memcpy(&owner->"<<ownerTable<<", &next, sizeof(next));\n"
       <<" owner->"<<ownerView<<" = lease;\n return 0;\n}\n"
       <<"static inline void ebpfos_release_owned_operations(struct "<<ownerType<<" *owner)\n{\n"
       <<" struct file *lease = owner->"<<ownerView<<";\n"
       <<" owner->"<<ownerView<<" = NULL;\n if (lease) fput(lease);\n}\n";
  }
  out<<"/* Diagnostic comparison, outside the operations call path. */\n"
       "static inline bool ebpfos_operations_preserved(const struct "<<record<<" *output,\n"
       " const struct "<<record<<" *original)\n{\n struct "<<record<<" expected;\n"
       " memcpy(&expected, original, sizeof(expected));\n";
  for (auto &b:bindings) out<<" expected."<<b.member<<" = output->"<<b.member<<";\n";
  out<<" return !memcmp(&expected, output, sizeof(expected));\n}\n";
  // Resolve every request before opening either output; a refused plan emits
  // no partial binding code. The build must check this tool's exit status.
  std::error_code error;
  raw_fd_ostream header(output,error); if (error) return fail(error.message());
  header<<code; header.close(); if (header.has_error()) return fail("header write failed");
  raw_fd_ostream facts(report,error); if (error) return fail(error.message());
  facts<<formatv("{0:2}\n",json::Value(std::move(rows)));
  facts.close(); return facts.has_error()?fail("report write failed"):0;
}
