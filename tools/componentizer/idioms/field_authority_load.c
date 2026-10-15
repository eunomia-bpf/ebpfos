/* SPDX-License-Identifier: GPL-2.0-only */
#define _POSIX_C_SOURCE 200809L
#include "field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <ctype.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct ebpfos_field_authority {
	struct ebpfos_named_field_access *writes;
	struct bpf_ebpfos_field_access *bound;
	size_t count;
};

void ebpfos_field_authority_close(struct ebpfos_field_authority *authority)
{
	if (!authority)
		return;
	for (size_t i = 0; i < authority->count; i++)
		free((void *)authority->writes[i].function);
	free(authority->writes);
	free(authority->bound);
	free(authority);
}

static int number(char **text, __u32 *value)
{
	char *end;
	unsigned long parsed;

	while (isspace((unsigned char)**text))
		++*text;
	if (!isdigit((unsigned char)**text))
		return -EINVAL;
	errno = 0;
	parsed = strtoul(*text, &end, 10);
	if (errno || parsed > UINT32_MAX || (*end && !isspace((unsigned char)*end)))
		return -EINVAL;
	*value = parsed;
	*text = end;
	return 0;
}

int ebpfos_field_authority_open(const char *path,
	struct ebpfos_field_authority **out)
{
	struct ebpfos_field_authority *authority;
	char *line = NULL;
	size_t capacity = 0;
	FILE *file;
	int rc = 0;

	if (!out)
		return -EINVAL;
	*out = NULL;
	if (!path)
		return -EINVAL;
	file = fopen(path, "r");
	if (!file)
		return -errno;
	authority = calloc(1, sizeof(*authority));
	if (!authority) {
		fclose(file);
		return -ENOMEM;
	}
	while (getline(&line, &capacity, file) >= 0) {
		struct ebpfos_named_field_access row = {};
		struct ebpfos_named_field_access *grown;
		char *name = line, *next;

		if (!strcmp(line, "function\tbtf_id\toffset\tsize\n") && !authority->count)
			continue;
		while (isspace((unsigned char)*name))
			name++;
		if (!*name)
			continue;
		next = name;
		while (*next && !isspace((unsigned char)*next))
			next++;
		if (!*next) { rc = -EINVAL; break; }
		*next++ = '\0';
		if (number(&next, &row.btf_id) || number(&next, &row.offset) ||
		    number(&next, &row.size) || !row.btf_id || !row.size ||
		    row.size > 8 || row.offset > UINT32_MAX - row.size) {
			rc = -EINVAL;
			break;
		}
		while (isspace((unsigned char)*next))
			next++;
		if (*next) { rc = -EINVAL; break; }
		if (authority->count == UINT32_MAX ||
		    authority->count >= SIZE_MAX / sizeof(*grown) - 1) {
			rc = -E2BIG;
			break;
		}
		grown = realloc(authority->writes, (authority->count + 1) * sizeof(*grown));
		if (!grown) { rc = -ENOMEM; break; }
		authority->writes = grown;
		row.function = strdup(name);
		if (!row.function) { rc = -ENOMEM; break; }
		authority->writes[authority->count++] = row;
	}
	if (ferror(file) && !rc)
		rc = -(errno ? errno : EIO);
	free(line);
	fclose(file);
	if (!rc && authority->count) {
		if (authority->count > SIZE_MAX / sizeof(*authority->bound))
			rc = -E2BIG;
		else {
			authority->bound = calloc(authority->count, sizeof(*authority->bound));
			if (!authority->bound)
				rc = -ENOMEM;
		}
	}
	if (rc)
		ebpfos_field_authority_close(authority);
	else
		*out = authority;
	return rc;
}

int ebpfos_field_authority_prepare(const struct btf *types,
	struct bpf_prog_load_opts *opts, struct ebpfos_field_authority *authority)
{
	__u32 count = 0;
	int rc;

	if (!authority || !opts)
		return -EINVAL;
	/* A handler can receive options allocated by an older linked libbpf.
	 * Never write beyond that object or silently omit component authority.
	 */
	if (opts->sz < offsetof(struct bpf_prog_load_opts, ebpfos_field_access_cnt) +
		       sizeof(opts->ebpfos_field_access_cnt))
		return -EOPNOTSUPP;
	rc = ebpfos_bind_field_authority(types,
		opts->func_info, opts->func_info_cnt, opts->func_info_rec_size,
		authority->writes, authority->count, authority->bound,
		authority->count, &count);
	if (rc)
		return rc;
	opts->prog_flags |= BPF_F_EBPFOS_COMPONENT;
	opts->ebpfos_field_accesses = count ? authority->bound : NULL;
	opts->ebpfos_field_access_cnt = count;
	return 0;
}
