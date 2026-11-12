// SPDX-License-Identifier: GPL-2.0-only
#include "btf_model.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FormatVariadic.h"
#include "llvm/Support/raw_ostream.h"
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <zlib.h>
#include <algorithm>
#include <fstream>
#include <functional>

using namespace llvm;
namespace e2 {
static void fail(const std::string &message) { report_fatal_error(StringRef(message)); }
std::string canonical(const Json &value) {
  if (auto *object = value.getAsObject()) {
    std::map<std::string, const Json *> sorted;
    for (auto &entry : *object) sorted[entry.first.str()] = &entry.second;
    std::string out = "{";
    for (auto &entry : sorted) {
      if (out.size() > 1) out += ',';
      out += canonical(Json(entry.first)) + ':' + canonical(*entry.second);
    }
    return out + '}';
  }
  if (auto *array = value.getAsArray()) {
    std::string out = "[";
    for (auto &element : *array) {
      if (out.size() > 1) out += ',';
      out += canonical(element);
    }
    return out + ']';
  }
  return formatv("{0}", value).str();
}
Json readJson(const std::string &path) {
  auto *file = gzopen(path.c_str(), "rb");
  if (!file) fail("cannot open " + path);
  std::string text; char buffer[65536]; int count;
  while ((count = gzread(file, buffer, sizeof(buffer))) > 0) text.append(buffer, count);
  gzclose(file);
  if (count < 0) fail("cannot read " + path);
  auto value = json::parse(text);
  if (!value) fail(toString(value.takeError()));
  return std::move(*value);
}
void writeJson(const std::string &path, const Json &value) {
  std::ofstream file(path);
  if (!file) fail("cannot write " + path);
  file << canonical(value) << '\n';
  if (!file) fail("failed writing " + path);
}
unsigned elfPointerSize(const std::string &path) {
  std::ifstream file(path, std::ios::binary); char ident[5];
  file.read(ident, 5);
  if (!file || std::string(ident, 4) != "\177ELF" || (ident[4] != 1 && ident[4] != 2))
    fail("expected matching ELF32/ELF64 image: " + path);
  return ident[4] == 1 ? 4 : 8;
}
static std::string kindName(uint32_t kind) {
  static const char *names[] = {"UNKN", "INT", "PTR", "ARRAY", "STRUCT", "UNION",
    "ENUM", "FWD", "TYPEDEF", "VOLATILE", "CONST", "RESTRICT", "FUNC", "FUNC_PROTO",
    "VAR", "DATASEC", "FLOAT", "DECL_TAG", "TYPE_TAG", "ENUM64"};
  return kind < sizeof(names)/sizeof(*names) ? names[kind] : "UNKNOWN";
}
static std::string lower(std::string value) {
  std::transform(value.begin(), value.end(), value.begin(), ::tolower); return value;
}
const btf_type *BtfModel::type(uint32_t id) const {
  auto *result = btf__type_by_id(data, id);
  if (!result) fail("missing BTF type " + std::to_string(id));
  return result;
}
std::string BtfModel::name(uint32_t id) const {
  auto *text = btf__name_by_offset(data, type(id)->name_off);
  return text && *text ? text : "(anon)";
}
std::string BtfModel::memberName(uint32_t id, unsigned index) const {
  auto *t=type(id);
  if (!btf_is_composite(t) || index>=btf_vlen(t)) fail("invalid BTF member");
  auto *text=btf__name_by_offset(data,btf_members(t)[index].name_off);
  return text ? text : "";
}
std::string BtfModel::enumeratorName(uint32_t id,unsigned index) const {
  auto *t=type(id);
  if((!btf_is_enum(t)&&!btf_is_enum64(t))||index>=btf_vlen(t))
    throw std::runtime_error("enum member index outside BTF declaration");
  unsigned offset=btf_is_enum64(t)?btf_enum64(t)[index].name_off:btf_enum(t)[index].name_off;
  auto *text=btf__name_by_offset(data,offset);
  if(!text)throw std::runtime_error("invalid BTF enum name");
  return text;
}
uint32_t BtfModel::resolve(uint32_t id) const {
  std::set<uint32_t> seen;
  while (id && seen.insert(id).second) {
    auto *t = type(id);
    if (!(btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t))) return id;
    id = t->type;
  }
  if (id) fail("cyclic BTF modifiers");
  return 0;
}
int64_t BtfModel::size(uint32_t id) const {
  id = resolve(id);
  if (!id) return -1;
  auto *t = type(id);
  if (btf_is_ptr(t)) return pointerBytes ? int64_t(pointerBytes) : -1;
  if (btf_is_array(t)) {
    auto *a = btf_array(t);
    if (!a->nelems) return 0;
    auto element = size(a->type);
    return element < 0 ? -1 : element * a->nelems;
  }
  return btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t) ||
         btf_is_composite(t) || btf_is_float(t) ? t->size : -1;
}
std::string BtfModel::nominal(uint32_t id, bool callable) {
  if (!id) return "";
  auto *t = type(id); auto k = btf_kind(t); auto n = name(id);
  if (btf_is_typedef(t) && n != "(anon)") {
    auto root = resolve(t->type);
    if (root && btf_is_struct(type(root)) && name(root) == "(anon)") return "typedef " + n;
  }
  if (btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t)) {
    auto target = nominal(t->type, callable);
    if (target.empty()) return "";
    if (btf_is_typedef(t) && callable) return target;
    return lower(kindName(k)) + " " + n + "(" + target + ")";
  }
  if ((btf_is_composite(t) || btf_is_any_enum(t)) && n != "(anon)")
    return lower(kindName(k)) + " " + n;
  // A pointer's nominal target is unchanged when debug emission supplies
  // only its forward declaration. Preserve struct/union identity; this
  // supplies no complete layout for an independently exported opaque type.
  if (btf_is_fwd(t) && n != "(anon)")
    return std::string(btf_kflag(t) ? "union " : "struct ") + n;
  return "";
}
std::string BtfModel::shape(uint32_t id, bool callable) {
  auto key = std::make_pair(id, callable); auto it = cachedShapes.find(key);
  if (it != cachedShapes.end()) return it->second;
  auto value = shapeImpl(id, callable, {}); cachedShapes[key] = value; return value;
}
std::string BtfModel::shapeImpl(uint32_t id, bool callable, std::set<uint32_t> visiting) {
  if (!id) return "void";
  auto *t = type(id); auto k = btf_kind(t); auto kn = kindName(k); auto n = name(id);
  // A tag is part of the pointer contract even for scalar/anonymous pointees,
  // where nominal() cannot name the target. Do not erase user/rcu/etc.
  if (btf_is_type_tag(t))
    return lower(kn) + " " + n + "(" + shapeImpl(t->type, callable, visiting) + ")";
  if (btf_is_mod(t) || btf_is_decl_tag(t))
    return lower(kn) + "(" + shapeImpl(t->type, callable, visiting) + ")";
  if (btf_is_typedef(t)) {
    auto target = shapeImpl(t->type, callable, visiting); auto root = resolve(t->type);
    if (callable && !(root && btf_is_struct(type(root)) && name(root) == "(anon)")) return target;
    return "typedef " + n + "(" + target + ")";
  }
  if (btf_is_ptr(t)) {
    auto target = nominal(t->type, callable);
    return "ptr(" + (target.empty() ? shapeImpl(t->type, callable, visiting) : target) + ")";
  }
  if (btf_is_array(t)) {
    auto *a = btf_array(t);
    return "array[" + std::to_string(a->nelems) + "](" + shapeImpl(a->type, callable, visiting) + ")";
  }
  if (btf_is_composite(t)) {
    if (!visiting.insert(id).second) return "recursive-" + lower(kn) + " " + n;
    json::Array fields;
    auto *members = btf_members(t);
    for (unsigned i = 0; i < btf_vlen(t); i++) {
      auto *text = btf__name_by_offset(data, members[i].name_off);
      fields.push_back(json::Array{text && *text ? text : "(anon)",
        shapeImpl(members[i].type, callable, visiting), btf_member_bit_offset(t, i),
        btf_member_bitfield_size(t, i)});
    }
    return lower(kn) + " " + n + " layout=" + canonical(
        json::Array{kn, n, t->size, std::move(fields)});
  }
  if (btf_is_func_proto(t)) {
    json::Array params; auto *p = btf_params(t);
    for (unsigned i = 0; i < btf_vlen(t); i++) params.push_back(shapeImpl(p[i].type, callable, visiting));
    return canonical(json::Array{"fn", shapeImpl(t->type, callable, visiting), std::move(params)});
  }
  if (btf_is_any_enum(t)) {
    json::Array values;
    for (unsigned i = 0; i < btf_vlen(t); i++) {
      if (btf_is_enum(t)) {
        auto &v = btf_enum(t)[i];
        // Match the established bpftool JSON encoding: ENUM stores s32,
        // which bpftool sign-extends before spelling an unsigned value.
        // Keeping that injective encoding preserves published type versions.
        Json number = btf_kflag(t) ? Json(int64_t(v.val)) : Json(uint64_t(int64_t(v.val)));
        values.push_back(json::Array{std::string(btf__name_by_offset(data,v.name_off)), std::move(number)});
      } else {
        auto &v = btf_enum64(t)[i]; uint64_t number = uint64_t(v.val_hi32) << 32 | v.val_lo32;
        values.push_back(json::Array{std::string(btf__name_by_offset(data,v.name_off)),
          btf_kflag(t) ? Json(int64_t(number)) : Json(number)});
      }
    }
    return canonical(json::Array{kn,n,t->size,btf_kflag(t) ? "SIGNED" : "UNSIGNED",std::move(values)});
  }
  if (btf_is_int(t)) {
    unsigned encoding = btf_int_encoding(t); std::string enc;
    for (auto entry : {std::make_pair(BTF_INT_SIGNED,"SIGNED"), std::make_pair(BTF_INT_CHAR,"CHAR"),
                       std::make_pair(BTF_INT_BOOL,"BOOL")})
      if (encoding & entry.first) { if (!enc.empty()) enc += "|"; enc += entry.second; }
    if (enc.empty()) enc = "(none)";
    return canonical(json::Array{kn,n,t->size,enc,btf_int_offset(t),btf_int_bits(t)});
  }
  unsigned sz = btf_is_float(t) || btf_is_datasec(t) ? t->size : 0;
  return lower(kn) + " " + n + " size=" + std::to_string(sz) + " encoding=";
}
void BtfModel::namedFields(uint32_t id, uint32_t base, std::set<uint32_t> visiting,
                          std::vector<Field> &fields) {
  if (!visiting.insert(id).second) return;
  auto *t = type(id); auto *members = btf_members(t);
  for (unsigned i = 0; i < btf_vlen(t); i++) {
    auto &m = members[i]; std::string n = btf__name_by_offset(data, m.name_off);
    uint32_t offset = base + btf_member_bit_offset(t,i), width = btf_member_bitfield_size(t,i);
    if (n.empty()) {
      auto root = resolve(m.type);
      if (root && btf_is_composite(type(root))) namedFields(root,offset,visiting,fields);
    } else {
      auto bytes = size(m.type);
      fields.push_back({n,shape(m.type),m.type,offset,width,width ? width : bytes < 0 ? -1 : bytes*8});
    }
  }
}
std::set<std::string> BtfModel::interfaceTypes(uint32_t id, std::set<uint32_t> visiting) {
  if (!id || !visiting.insert(id).second) return {};
  auto *t = type(id); auto n = name(id);
  if (btf_is_typedef(t)) {
    auto root = resolve(t->type);
    if (root && btf_is_struct(type(root)) && name(root) == "(anon)") return {n};
  }
  if (btf_is_struct(t) && n != "(anon)") return {n};
  if (btf_is_ptr(t) || btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t))
    return interfaceTypes(t->type,visiting);
  if (btf_is_array(t)) return interfaceTypes(btf_array(t)->type,visiting);
  if (btf_is_func_proto(t)) {
    auto result = interfaceTypes(t->type,visiting); auto *p = btf_params(t);
    for (unsigned i=0;i<btf_vlen(t);i++) {
      auto more = interfaceTypes(p[i].type,visiting); result.insert(more.begin(),more.end());
    }
    return result;
  }
  return {};
}
std::string BtfModel::summaryShape(uint32_t id) {
  if(!id)return "void";
  auto *t=type(id);auto n=nominal(id,false);
  if(!n.empty())return n;
  if(btf_is_ptr(t))return "ptr("+summaryShape(t->type)+")";
  if(btf_is_typedef(t) || btf_is_type_tag(t))
    return lower(kindName(btf_kind(t)))+" "+name(id)+"("+summaryShape(t->type)+")";
  if(btf_is_mod(t))
    return lower(kindName(btf_kind(t)))+"("+summaryShape(t->type)+")";
  if(btf_is_array(t))return "array["+std::to_string(btf_array(t)->nelems)+"]("+summaryShape(btf_array(t)->type)+")";
  // Anonymous composite/function graphs are deliberately represented by their
  // real BTF identity rather than recursively expanding the whole kernel.
  if(btf_is_composite(t) || btf_is_func_proto(t))return lower(kindName(btf_kind(t)))+"#"+std::to_string(id);
  return shape(id);
}
BtfModel::BtfModel(const std::string &path, unsigned pointerBytes, bool fieldSummary) : pointerBytes(pointerBytes) {
  data = btf__parse(path.c_str(),nullptr);
  if (libbpf_get_error(data)) fail("cannot parse BTF: " + path);
  for (uint32_t id=1;id<btf__type_cnt(data);id++) {
    auto *t=type(id); auto n=name(id); uint32_t root=id;
    if (btf_is_typedef(t)) {
      root=resolve(t->type);
      if (!root || !btf_is_struct(type(root)) || name(root)!="(anon)") continue;
    } else if (!btf_is_struct(t)) continue;
    if (n=="(anon)") continue;
    t=type(root); json::Array fields, callable;
    for (unsigned i=0;i<btf_vlen(t);i++) {
      auto &m=btf_members(t)[i]; auto *text=btf__name_by_offset(data,m.name_off);
      fields.push_back(json::Array{text && *text ? text : "(anon)",fieldSummary?summaryShape(m.type):shape(m.type),
        btf_member_bit_offset(t,i),btf_member_bitfield_size(t,i)});
      callable.push_back(fieldSummary?summaryShape(m.type):shape(m.type,true));
    }
    auto version=canonical(json::Object{{"name",n},{"size",t->size},{"fields",json::Array(fields)}});
    Layout layout{id,root,t->size,n,version,{},json::Object{
      {"btf_id",id},{"version",version},{"size",t->size},{"fields",std::move(fields)},
      {"canonical_field_types",std::move(callable)}}};
    if (root!=id) layout.json["layout_btf_id"]=root;
    if(!fieldSummary)namedFields(root,0,{},layout.fields);
    layouts[n].push_back(std::move(layout));
  }
  for (uint32_t id=1;id<btf__type_cnt(data);id++) {
    auto *t=type(id); if (!btf_is_func(t)) continue;
    if(fieldSummary) {
      auto *prototype=type(t->type);json::Array arguments;
      for(unsigned k=0;k<btf_vlen(prototype);++k)arguments.push_back(summaryShape(btf_params(prototype)[k].type));
      auto description=canonical(json::Array{"fn",summaryShape(prototype->type),std::move(arguments)});
      functions[name(id)].push_back(json::Object{{"btf_id",id},{"prototype",description},{"canonical_prototype",description}});
      continue;
    }
    json::Object versions;
    for (auto &n:interfaceTypes(t->type)) {
      std::set<std::string> layoutsForName;
      for (auto &l:layouts[n]) layoutsForName.insert(l.version);
      if (!layoutsForName.empty()) versions[n]=layoutsForName.size()==1 ? Json(*layoutsForName.begin()) : Json(nullptr);
    }
    functions[name(id)].push_back(json::Object{{"btf_id",id},{"prototype",shape(t->type)},
      {"canonical_prototype",shape(t->type,true)},{"type_versions",std::move(versions)}});
  }
}
BtfModel::~BtfModel() { btf__free(data); }
const Layout &BtfModel::oneLayout(const std::string &name) const {
  auto it=layouts.find(name);
  if (it==layouts.end() || it->second.size()!=1) fail("expected one BTF layout for "+name);
  return it->second.front();
}
json::Object BtfModel::versionsJson() const {
  json::Object out;
  for (auto &entry:layouts) {
    json::Array layouts;
    for (auto &l:entry.second) layouts.push_back(json::Object(l.json));
    out[entry.first]=std::move(layouts);
  }
  return out;
}
json::Object BtfModel::functionsJson() const {
  json::Object out;
  for (auto &entry:functions) {
    json::Array functions;
    for (auto &f:entry.second) functions.push_back(json::Object(f));
    out[entry.first]=std::move(functions);
  }
  return out;
}
std::set<std::tuple<std::string,std::string,uint32_t>> BtfModel::atOffset(
    const std::string &name,uint64_t offset) const {
  std::set<std::tuple<std::string,std::string,uint32_t>> result;
  auto it=layouts.find(name); if(it==layouts.end()) return result;
  for(auto &l:it->second) for(auto &f:l.fields) {
    if(f.bits==offset) result.emplace(f.name,f.type,f.width);
    auto id=resolve(f.id); auto *t=type(id);
    if(!f.width && btf_is_array(t)) {
      auto stride=size(btf_array(t)->type); auto count=btf_array(t)->nelems;
      if(stride>0 && count && f.bits+uint64_t(stride)*8*count<=uint64_t(l.size)*8 &&
         offset>=f.bits && offset<f.bits+uint64_t(stride)*8*count && (offset-f.bits)%(stride*8)==0)
        result.emplace(f.name,f.type,0);
    }
  }
  return result;
}
}
