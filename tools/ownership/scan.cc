#include <clang-c/Index.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

static std::string str(CXString s) {
  const char *p = clang_getCString(s);
  std::string out = p ? p : "";
  clang_disposeString(s);
  return out;
}

static std::string location(CXCursor c, unsigned *line = nullptr) {
  CXFile file;
  unsigned column, offset, row;
  clang_getExpansionLocation(clang_getCursorLocation(c), &file, &row, &column,
                             &offset);
  if (line) *line = row;
  return file ? str(clang_getFileName(file)) : "";
}

static std::string source(CXCursor c) {
  CXSourceRange range = clang_getCursorExtent(c);
  CXTranslationUnit tu = clang_Cursor_getTranslationUnit(c);
  CXToken *tokens = nullptr;
  unsigned count = 0;
  clang_tokenize(tu, range, &tokens, &count);
  std::string out;
  for (unsigned i = 0; i < count; ++i) {
    if (i) out += ' ';
    out += str(clang_getTokenSpelling(tu, tokens[i]));
  }
  clang_disposeTokens(tu, tokens, count);
  return out;
}

static bool within(CXCursor child, CXCursor parent) {
  CXSourceRange a = clang_getCursorExtent(child), b = clang_getCursorExtent(parent);
  CXFile fa, fb;
  unsigned row, col, as, ae, bs, be;
  clang_getExpansionLocation(clang_getRangeStart(a), &fa, &row, &col, &as);
  clang_getExpansionLocation(clang_getRangeEnd(a), &fa, &row, &col, &ae);
  clang_getExpansionLocation(clang_getRangeStart(b), &fb, &row, &col, &bs);
  clang_getExpansionLocation(clang_getRangeEnd(b), &fb, &row, &col, &be);
  return clang_File_isEqual(fa, fb) && bs <= as && ae <= be;
}

struct State {
  std::vector<CXCursor> parents;
  std::string function, function_file;
};

static CXChildVisitResult visit(CXCursor c, CXCursor, CXClientData data) {
  auto *s = static_cast<State *>(data);
  CXCursorKind kind = clang_getCursorKind(c);
  std::string old_fn = s->function, old_file = s->function_file;
  if (kind == CXCursor_FunctionDecl && clang_isCursorDefinition(c)) {
    s->function = str(clang_getCursorSpelling(c));
    s->function_file = location(c);
  }
  if (kind == CXCursor_CallExpr && !s->function.empty()) {
    CXCursor target = clang_getCursorReferenced(c);
    if (!clang_Cursor_isNull(target)) {
      unsigned line;
      std::string file = location(c, &line);
      printf("CALL\t%s\t%s\t%s\t%u\n", s->function.c_str(),
             str(clang_getCursorSpelling(target)).c_str(), file.c_str(), line);
    }
  }
  if (kind == CXCursor_MemberRefExpr && !s->function.empty()) {
    CXCursor field = clang_getCursorReferenced(c);
    CXCursor record = clang_getCursorSemanticParent(field);
    std::string type = str(clang_getCursorSpelling(record));
    std::string name = str(clang_getCursorSpelling(field));
    if (type == "pipe_inode_info" || type == "pipe_buffer" ||
        type == "file" || type == "inode" || type == "folio" ||
        type == "page" || type == "task_struct" ||
        type == "shmem_inode_info" || type == "address_space") {
      std::string mode = "R";
      for (auto it = s->parents.rbegin(); it != s->parents.rend(); ++it) {
        CXCursorKind pk = clang_getCursorKind(*it);
        if (pk == CXCursor_UnaryOperator) {
          std::string op = source(*it);
          if (op.find("++") != std::string::npos ||
              op.find("--") != std::string::npos) mode = "RW";
          break;
        }
        if (pk == CXCursor_BinaryOperator || pk == CXCursor_CompoundAssignOperator) {
          std::string expr = source(*it);
          auto equal = expr.find('=');
          auto field_text = source(c);
          auto pos = expr.find(field_text);
          if (equal != std::string::npos && pos != std::string::npos && pos < equal &&
              within(c, *it)) mode = pk == CXCursor_CompoundAssignOperator ? "RW" : "W";
          break;
        }
        if (pk == CXCursor_CallExpr || pk == CXCursor_ReturnStmt ||
            pk == CXCursor_IfStmt) break;
      }
      unsigned line;
      std::string file = location(c, &line);
      std::string path = source(c);
      if (name.empty()) {
        auto end = path.find_last_not_of(" \t");
        auto start = path.find_last_of(" .>\t", end);
        if (end != std::string::npos)
          name = path.substr(start == std::string::npos ? 0 : start + 1,
                             end - (start == std::string::npos ? 0 : start + 1) + 1);
      }
      std::replace(path.begin(), path.end(), '\t', ' ');
      std::replace(path.begin(), path.end(), '\n', ' ');
      printf("%s\t%s\t%s\t%s\t%s\t%u\t%s\t%s\n", type.c_str(),
             name.c_str(), mode.c_str(), s->function.c_str(),
             s->function_file.c_str(), line, file.c_str(), path.c_str());
    }
  }
  s->parents.push_back(c);
  clang_visitChildren(c, visit, data);
  s->parents.pop_back();
  s->function = old_fn;
  s->function_file = old_file;
  return CXChildVisit_Continue;
}

int main(int argc, char **argv) {
  if (argc < 3) return 2;
  CXIndex index = clang_createIndex(0, 0);
  CXTranslationUnit tu = nullptr;
  int err = clang_parseTranslationUnit2(index, argv[1], argv + 2, argc - 2,
                                         nullptr, 0, CXTranslationUnit_None, &tu);
  if (err || !tu) {
    fprintf(stderr, "parse failed: %s (%d)\n", argv[1], err);
    return 1;
  }
  auto diagnostics = clang_getNumDiagnostics(tu);
  bool failed = false;
  for (unsigned i = 0; i < diagnostics; ++i) {
    CXDiagnostic d = clang_getDiagnostic(tu, i);
    if (clang_getDiagnosticSeverity(d) >= CXDiagnostic_Error) {
      failed = true;
      fprintf(stderr, "%s\n", str(clang_formatDiagnostic(d, clang_defaultDiagnosticDisplayOptions())).c_str());
    }
    clang_disposeDiagnostic(d);
  }
  State state;
  clang_visitChildren(clang_getTranslationUnitCursor(tu), visit, &state);
  clang_disposeTranslationUnit(tu);
  clang_disposeIndex(index);
  return failed ? 1 : 0;
}
