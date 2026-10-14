// Parse the compiler's .def format through the C preprocessor, retaining
// declarations/contracts as metadata. This emits no function body or ABI.
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <initializer_list>
#include <string>
#include <vector>

using namespace llvm;
static json::Array entries, sources, contracts;

static std::string token(const char *text) {
  auto parsed = json::parse(text);
  if (parsed && parsed->getAsString())
    return parsed->getAsString()->str();
  if (!parsed) consumeError(parsed.takeError());
  return text;
}

static void source(std::string original, std::string native) {
  sources.push_back(json::Object{{"source", original}, {"native", native}});
}

static void entry(const char *macro, std::initializer_list<const char *> args) {
  std::vector<std::string> names;
  json::Array arguments;
  for (auto arg : args) { names.push_back(token(arg)); arguments.push_back(names.back()); }
  entries.push_back(json::Object{{"macro", macro}, {"arguments", std::move(arguments)}});
  source(names[0], names[1]);
}

static void contract(const char *macro, std::initializer_list<const char *> args) {
  json::Array arguments;
  for (auto arg : args) arguments.push_back(token(arg));
  contracts.push_back(json::Object{{"macro", macro}, {"arguments", std::move(arguments)}});
}

int main() {
#define NATIVE_FUNCTION(s, n, f) entry("NATIVE_FUNCTION", {#s, #n, #f});
#define NATIVE_INLINE_FUNCTION(s, n, f) entry("NATIVE_INLINE_FUNCTION", {#s, #n, #f});
#define NATIVE_STATIC_CALL(s, n, r, t, f) entry("NATIVE_STATIC_CALL", {#s, #n, #r, #t, #f});
#define NATIVE_ALIAS(s, n) source(token(#s), token(#n));
#define NATIVE_PROTOTYPE(s)
#define NATIVE_ARG(n, i, t) contract("NATIVE_ARG", {#n, #i, #t});
#define NATIVE_POINTEE_TAG(n, i, t) contract("NATIVE_POINTEE_TAG", {#n, #i, #t});
#define NATIVE_ENUM_MAX(n, i, r, t) contract("NATIVE_ENUM_MAX", {#n, #i, #r, #t});
#define NATIVE_COUNT_MAX(n, i, t) contract("NATIVE_COUNT_MAX", {#n, #i, #t});
#include NATIVE_DEFINITION
  outs() << json::Value(json::Object{{"entries", std::move(entries)},
                                   {"sources", std::move(sources)},
                                   {"contracts", std::move(contracts)}}) << '\n';
}
