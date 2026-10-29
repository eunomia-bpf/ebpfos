// SPDX-License-Identifier: MIT
/* Resolve A1's symbolic scalar IDs with the image's ordinary libbpf reader. */
#include <stdio.h>
#include <string.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>

int main(int argc, char **argv)
{
 static const struct { const char *name; int kind; } kinds[] = {
  {"func", BTF_KIND_FUNC}, {"struct", BTF_KIND_STRUCT},
  {"union", BTF_KIND_UNION}, {"var", BTF_KIND_VAR},
  {"typedef", BTF_KIND_TYPEDEF}, {"enum", BTF_KIND_ENUM},
 };
 struct btf *btf;
 char symbol[1024];
 const char prefix[] = "__ebpfos_btf_id_";
 int sizes = argc == 3 && !strcmp(argv[1], "--sizes");
 const char *image;
 if (argc != 2 && !sizes) return 2;
 image = argv[sizes ? 2 : 1];
 btf = btf__parse(image, NULL);
 if (libbpf_get_error(btf)) return 1;
 puts("symbol,id");
 while (fgets(symbol, sizeof(symbol), stdin)) {
  char *separator;
  int kind = 0, id;
  symbol[strcspn(symbol, "\r\n")] = 0;
  if (sizes) {
   long long width;
   id = btf__find_by_name_kind(btf, symbol, BTF_KIND_STRUCT);
   width = id > 0 ? btf__resolve_size(btf, id) : id;
   if (width <= 0) { fprintf(stderr, "Missing native BTF record layout: %s\n", symbol); return 1; }
   printf("%s,%lld\n", symbol, width);
   continue;
  }
  if (strncmp(symbol, prefix, sizeof(prefix)-1)) return 2;
  separator = strstr(symbol+sizeof(prefix)-1, "__");
  if (!separator || !separator[2]) return 2;
  for (unsigned i=0; i<sizeof(kinds)/sizeof(kinds[0]); i++)
   if (strlen(kinds[i].name) == (size_t)(separator-symbol-sizeof(prefix)+1) &&
       !strncmp(symbol+sizeof(prefix)-1, kinds[i].name, strlen(kinds[i].name)))
    kind = kinds[i].kind;
  if (!kind) return 2;
  id = btf__find_by_name_kind(btf, separator+2, kind);
  if (id <= 0) {
   fprintf(stderr, "BTF ID is absent in %s: %s (%d)\n", image, symbol, id);
   btf__free(btf);
   return 1;
  }
  printf("%s,%d\n", symbol, id);
 }
 btf__free(btf);
 return ferror(stdin) ? 1 : 0;
}
