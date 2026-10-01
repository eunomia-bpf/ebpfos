// SPDX-License-Identifier: GPL-2.0
/* Read Clang's AST JSON, preserving kernel capability and cleanup metadata. */
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"

#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>

using namespace llvm;

struct Fact {
  std::set<std::string> acquire, release, require, cleanup;
};

static std::string value(const json::Object &node, StringRef key) {
  if (auto text = node.getString(key)) return text->str();
  return {};
}

static const json::Object *object(const json::Object &node, StringRef key) {
  return node.getObject(key);
}

static std::string parameter(const json::Value &node) {
  auto *entry = node.getAsObject();
  if (!entry) return {};
  if (auto *decl = object(*entry, "referencedDecl"))
    if (value(*decl, "kind") == "ParmVarDecl") return value(*decl, "name");
  if (auto *children = entry->getArray("inner"))
    for (const auto &child : *children)
      if (auto name = parameter(child); !name.empty()) return name;
  return {};
}

static std::string callee(const json::Value &node) {
  auto *entry = node.getAsObject();
  if (!entry) return {};
  if (auto *decl = object(*entry, "referencedDecl"))
    if (value(*decl, "kind") == "FunctionDecl") return value(*decl, "name");
  if (auto *children = entry->getArray("inner"))
    for (const auto &child : *children)
      if (auto name = callee(child); !name.empty()) return name;
  return {};
}

static void cleanupCalls(const json::Value &node, std::set<std::string> &calls) {
  auto *entry = node.getAsObject();
  if (!entry) return;
  if (value(*entry, "kind") == "CallExpr") {
    if (auto *children = entry->getArray("inner"))
      if (!children->empty())
        if (auto name = callee((*children)[0]); !name.empty()) calls.insert(name);
  }
  if (auto *children = entry->getArray("inner"))
    for (const auto &child : *children) cleanupCalls(child, calls);
}

static void visit(const json::Value &node, std::map<std::string, Fact> &facts,
                  const std::set<std::string> &imports) {
  auto *entry = node.getAsObject();
  if (!entry) return;
  if (value(*entry, "kind") == "FunctionDecl") {
    std::string name = value(*entry, "name");
    if (imports.count(name)) {
      Fact &fact = facts[name];
      if (auto *children = entry->getArray("inner"))
        for (const auto &child : *children) {
          auto *item = child.getAsObject();
          if (!item) continue;
          std::set<std::string> *target = nullptr;
          std::string kind = value(*item, "kind");
          if (kind == "AcquireCapabilityAttr") target = &fact.acquire;
          if (kind == "ReleaseCapabilityAttr") target = &fact.release;
          if (kind == "RequiresCapabilityAttr") target = &fact.require;
          if (!target) continue;
          if (auto *args = item->getArray("inner"))
            for (const auto &arg : *args)
              if (auto name = parameter(arg); !name.empty()) target->insert(name);
        }
    }
    if (StringRef(name).starts_with("__free_")) {
      std::set<std::string> calls;
      cleanupCalls(node, calls);
      for (const auto &call : calls)
        if (imports.count(call)) facts[call].cleanup.insert(name);
    }
  }
  if (auto *children = entry->getArray("inner"))
    for (const auto &child : *children) visit(child, facts, imports);
}

static bool documents(const char *path, std::map<std::string, Fact> &facts,
                      const std::set<std::string> &imports) {
  std::ifstream input(path);
  if (!input) { errs() << "cannot read " << path << '\n'; return false; }
  std::string document;
  char byte;
  int depth = 0;
  bool quoted = false, escaped = false;
  while (input.get(byte)) {
    if (depth == 0 && byte != '{') continue;
    document += byte;
    if (quoted) {
      if (escaped) escaped = false;
      else if (byte == '\\') escaped = true;
      else if (byte == '"') quoted = false;
    } else if (byte == '"') quoted = true;
    else if (byte == '{') depth++;
    else if (byte == '}' && --depth == 0) {
      auto parsed = json::parse(document);
      if (!parsed) { errs() << "bad AST JSON in " << path << '\n'; return false; }
      visit(*parsed, facts, imports);
      document.clear();
    }
  }
  return depth == 0;
}

static void printSet(const std::set<std::string> &items) {
  bool first = true;
  for (const auto &item : items) {
    if (!first) outs() << ',';
    outs() << item;
    first = false;
  }
}

int main(int argc, char **argv) {
  if (argc < 3) {
    errs() << "usage: " << argv[0] << " bindings.tsv ast.json ...\n";
    return 2;
  }
  std::ifstream input(argv[1]);
  if (!input) return 1;
  std::set<std::string> imports;
  std::string row;
  std::getline(input, row);
  while (std::getline(input, row)) {
    auto start = row.find('\t');
    auto end = row.find('\t', start + 1);
    if (start != std::string::npos && end != std::string::npos)
      imports.insert(row.substr(start + 1, end - start - 1));
  }
  std::map<std::string, Fact> facts;
  for (int i = 2; i < argc; i++)
    if (!documents(argv[i], facts, imports)) return 1;
  outs() << "import\tacquire_arg\trelease_arg\trequire_arg\tcleanup_class\n";
  for (const auto &name : imports) {
    Fact &fact = facts[name];
    outs() << name << '\t'; printSet(fact.acquire);
    outs() << '\t'; printSet(fact.release);
    outs() << '\t'; printSet(fact.require);
    outs() << '\t'; printSet(fact.cleanup);
    outs() << '\n';
  }
}
