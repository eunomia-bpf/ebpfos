// SPDX-License-Identifier: GPL-2.0-only
// Bulk native registration metadata from a generated boundary and original BTF.
// No bodies, prototypes, parameter tags or indirect target sets are invented.
#include "../btf_image.h"
#include "declarations.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <regex>

using namespace llvm;

static std::string read(const char *path) {
  auto input = MemoryBuffer::getFile(path);
  if (!input) report_fatal_error(Twine("cannot read ") + path);
  return (*input)->getBuffer().str();
}

// Accept a one-name-per-line list, TSV, or CSV with a 'function' column.
// Quoted CSV cells may contain delimiters, quotes and newlines.
static std::vector<std::pair<std::string, std::string>> names(StringRef input) {
  std::vector<std::vector<std::string>> rows;
  std::vector<std::string> row;
  std::string cell;
  char delimiter = input.take_front(input.find('\n')).contains('\t') ? '\t' : ',';
  bool quoted = false, closed = false;
  for (size_t i = 0; i < input.size(); ++i) {
    char c = input[i];
    if (quoted) {
      if (c != '"') cell += c;
      else if (i + 1 < input.size() && input[i + 1] == '"') { cell += '"'; ++i; }
      else { quoted = false; closed = true; }
      continue;
    }
    if (c == '"') {
      if (!cell.empty() || closed) report_fatal_error("malformed boundary CSV quote");
      quoted = true;
    } else if (c == delimiter || c == '\n') {
      row.push_back(cell); cell.clear(); closed = false;
      if (c == '\n') { rows.push_back(row); row.clear(); }
    } else if (c != '\r') {
      if (closed) report_fatal_error("text after boundary CSV quote");
      cell += c;
    }
  }
  if (quoted) report_fatal_error("unterminated boundary CSV quote");
  if (!cell.empty() || !row.empty() || closed) { row.push_back(cell); rows.push_back(row); }
  if (rows.empty()) return {};
  unsigned column = 0, nativeColumn = ~0U;
  bool header = false;
  for (unsigned i = 0; i < rows.front().size(); ++i)
    if (rows.front()[i] == "native_symbol") nativeColumn = i;
  for (unsigned i = 0; i < rows.front().size(); ++i)
    if (rows.front()[i] == "function") { column = i; header = true; break; }
  if (!header && rows.front().size() != 1)
    report_fatal_error("boundary table needs a function column");
  std::vector<std::pair<std::string, std::string>> result;
  for (size_t i = header ? 1 : 0; i < rows.size(); ++i) {
    if (rows[i].size() == 1 && rows[i][0].empty()) continue;
    if (column >= rows[i].size() || (!header && rows[i].size() != 1))
      report_fatal_error("malformed boundary row");
    if (nativeColumn != ~0U && nativeColumn >= rows[i].size())
      report_fatal_error("missing native_symbol in boundary row");
    result.emplace_back(rows[i][column], nativeColumn == ~0U ? rows[i][column] : rows[i][nativeColumn]);
  }
  return result;
}

struct Code { unsigned count = 0; bool live = false; };

int main(int argc, char **argv) {
  if (argc != 6) {
    errs() << "usage: register-boundary BOUNDARY BASE_DEF IMAGE_BTF IMAGE_ELF OUTPUT_DEF\n";
    return 2;
  }
  ebpfos::BTF image(argv[3]);
  if (!image.data) { errs() << image.error << '\n'; return 1; }
  auto object = object::ObjectFile::createObjectFile(argv[4]);
  if (!object) { errs() << toString(object.takeError()) << '\n'; return 1; }
  if (!isa<object::ELFObjectFileBase>(object->getBinary())) {
    errs() << "boundary registration requires original ELF\n"; return 1;
  }
  std::map<std::string, Code> code;
  for (auto symbol : object->getBinary()->symbols()) {
    auto name = symbol.getName(); auto section = symbol.getSection();
    if (!name || !section) {
      if (!name) consumeError(name.takeError());
      if (!section) consumeError(section.takeError());
      continue;
    }
    if (*section == object->getBinary()->section_end()) continue;
    auto sectionName = (*section)->getName();
    if (!sectionName) { consumeError(sectionName.takeError()); continue; }
    auto &entry = code[name->str()]; ++entry.count;
    entry.live = (*section)->isText() && object::ELFSymbolRef(symbol).getSize() &&
      !sectionName->starts_with(".init") && !sectionName->starts_with(".exit");
  }
  std::string base = read(argv[2]);
  auto baseList = ebpfos::native_set::read(argv[2]);
  std::set<std::string> existing;
  for (const auto &entry : baseList.entries) existing.insert(entry.first);
  // Never replace flags on a pre-existing kfunc (e.g. acquire/release).
  std::set<unsigned> originalKfuncs;
  for (unsigned id = 1; id < btf__type_cnt(image.data); ++id) {
    auto *t = image.type(id);
    if (btf_is_decl_tag(t) && image.name(id) == "bpf_kfunc" &&
        btf_decl_tag(t)->component_idx == -1) originalKfuncs.insert(t->type);
  }
  std::ofstream out(argv[5]);
  if (!out) { errs() << "cannot write boundary definition\n"; return 1; }
  out << base << "\n/* Generated native boundary: unchanged original FUNC prototypes. */\n";
  std::set<std::string> seen;
  std::regex identifier("[A-Za-z_][A-Za-z_0-9]*");
  json::Array rows;
  unsigned selected = 0, failed = 0, retained = 0;
  for (const auto &requested : names(read(argv[1]))) {
    const auto &source = requested.first, &name = requested.second;
    json::Object row{{"function", source}, {"native_symbol", name}};
    std::string why;
    auto ids = image.find(BTF_KIND_FUNC, name);
    auto mappedSource=baseList.sources.find(source);
    if(mappedSource!=baseList.sources.end() && mappedSource->second!=name) {
      // Check source ownership even when the requested native symbol is new.
      // Otherwise this emits a second, conflicting source binding into the
      // strict compiler list while the C capture preprocessor accepts it.
      row["status"]="failed";row["reason"]="source already binds another native symbol";
      row["reasons"]=json::Array{"source already binds another native symbol"};++failed;
    }
    else if (!seen.insert(name).second) row["status"] = "duplicate";
    else if (existing.count(name)) {
      if (mappedSource == baseList.sources.end())
        out << "NATIVE_ALIAS(" << formatv("{0}", json::Value(source)).str() << ", " << name << ")\n";
      row["status"] = "existing"; ++retained;
    }
    else {
      // Eligibility failures overlap. A symbol spelling cannot establish a
      // prototype or executable body, so retain every failed condition.
      json::Array reasons;
      auto reject = [&](StringRef reason) {
        if (!why.empty()) why += "; ";
        why += reason.str(); reasons.push_back(reason.str());
      };
      if (ids.empty()) reject("no original BTF FUNC prototype (missing or inline-only)");
      else if (ids.size() != 1) reject("ambiguous original BTF FUNC prototype");
      else if (!image.type(image.type(ids.front())->type) ||
               !btf_is_func_proto(image.type(image.type(ids.front())->type)))
        reject("invalid original FUNC_PROTO");
      else if (originalKfuncs.count(ids.front()))
        reject("existing kfunc flags must be retained by its original registration");
      if (!code.count(name)) reject("no original executable symbol (missing or inline-only)");
      else if (code[name].count != 1) reject("ambiguous original executable symbol");
      else if (!code[name].live) reject("not live executable code (data, zero extent, or init/exit lifetime)");
      if (!std::regex_match(name, identifier)) reject("symbol needs an import alias");
      if (!why.empty()) {
        row["status"] = "failed"; row["reason"] = why;
        row["reasons"] = std::move(reasons); ++failed;
      }
      else {
        unsigned proto = image.type(ids.front())->type;
        auto *p = image.type(proto);
        auto *result = image.type(image.strip(p->type));
        std::string flags = "KF_DESTRUCTIVE";
        if (result && btf_is_ptr(result)) flags += " | KF_RET_NULL";
        out << "NATIVE_FUNCTION(" << formatv("{0}", json::Value(source)).str() << ", " << name << ", " << flags << ")\n";
        row["status"] = "selected"; row["prototype_id"] = proto;
        row["arguments"] = btf_vlen(p); ++selected;
        // These do not prevent metadata registration. The stock call checker
        // and compiler retain their ABI/extent obligations at every call.
        if (btf_vlen(p) > 5) row["call_limit"] = "more than five BPF argument registers";
        for (unsigned i = 0; i < btf_vlen(p); ++i)
          if (!btf_params(p)[i].type) row["call_limit"] = "variadic prototype";
      }
    }
    rows.push_back(std::move(row));
  }
  out.close();
  if (!out) { errs() << "boundary definition write failed\n"; return 1; }
  outs() << formatv("{0:2}\n", json::Value(json::Object{
    {"requested", rows.size()}, {"additional", selected}, {"existing", retained},
    {"failed", failed}, {"entries", std::move(rows)}}));
}
