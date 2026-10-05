/* Host ELF/BTF diagnostic only. Never loads or rewrites a BPF object. */
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static char first[1024];
static int diagnostic(enum libbpf_print_level level, const char *format, va_list args)
{
	char line[1024];
	vsnprintf(line, sizeof(line), format, args);
	fputs(line, stderr);
	if (level == LIBBPF_WARN && !first[0]) {
		strncpy(first, line, sizeof(first) - 1);
		first[strcspn(first, "\n\r\t")] = 0;
	}
	return 0;
}

int main(void)
{
	char path[8192];
	libbpf_set_print(diagnostic);
	puts("object\topen_error\tload_entries\tfirst_diagnostic");
	while (fgets(path, sizeof(path), stdin)) {
		struct bpf_object *object;
		struct bpf_program *program;
		unsigned entries = 0;
		long error;
		path[strcspn(path, "\n\r")] = 0;
		first[0] = 0;
		object = bpf_object__open_file(path, NULL);
		error = libbpf_get_error(object);
		if (!error) {
			bpf_object__for_each_program(program, object)
				entries++;
			bpf_object__close(object);
		}
		printf("%s\t%ld\t%u\t%s\n", path, error, entries, first);
	}
	return ferror(stdin) ? 1 : 0;
}
