// SPDX-License-Identifier: MIT
/* The selfhost stage's publication validator, driven over real transactions.
 *
 * The stage publishes a set of independently loaded providers.  Before this
 * test the validator checked each record's operands and that its identities
 * were nonzero, so a transaction with the right shape and the wrong members
 * was admitted: four CPU roots could name four different CPU-entry components,
 * two roots could claim the same identity, and the APIC-timer and UART
 * providers could share one.
 *
 * The positive case is the transaction a real four-vCPU run published, byte
 * for byte.  Every negative is that same transaction with one field changed,
 * so each assertion is about the member set rather than about a synthetic
 * document.  The validator is compiled from the stage's own source with its
 * entry point renamed, so what is tested is the shipping code path.
 */
#define main ebpfos_selfhost_stage_main
#include "ebpfos-selfhost-stage.c"
#undef main

#include <stdlib.h>

#define RECORDS EBPFOS_SUCCESSOR_PUBLICATION_ROOTS

static unsigned char *transaction;
static size_t transaction_bytes;
static unsigned char image_digest[EBPFOS_SHA256_SIZE];
static unsigned failures;

static struct ebpfos_runtime_successor_transaction_record *record_at(
	unsigned char *copy, unsigned index)
{
	struct ebpfos_runtime_successor_transaction_header *header = (void *)copy;

	return (struct ebpfos_runtime_successor_transaction_record *)
		(copy + header->header_bytes) + index;
}

static unsigned char *duplicate(void)
{
	unsigned char *copy = malloc(transaction_bytes);

	if (!copy) {
		fprintf(stderr, "out of memory\n");
		exit(2);
	}
	memcpy(copy, transaction, transaction_bytes);
	return copy;
}

static void expect(const char *what, unsigned char *copy, int wanted)
{
	int seen = validate_publication(copy, transaction_bytes, image_digest);

	if (seen != wanted) {
		fprintf(stderr, "FAIL %s: validate_publication=%d wanted=%d\n",
			what, seen, wanted);
		failures++;
	}
	free(copy);
}

/* The index of the n-th record of one kind, or RECORDS when absent. */
static unsigned find_kind(unsigned kind, unsigned skip)
{
	unsigned index;

	for (index = 0; index < RECORDS; index++)
		if (record_at(transaction, index)->kind == kind && !skip--)
			return index;
	return RECORDS;
}

int main(int argc, char **argv)
{
	unsigned char *copy;
	unsigned cpu_a, cpu_b, apic, uart, index;
	struct stat status;
	int fd;

	if (argc != 3) {
		fprintf(stderr,
			"usage: %s <root-publication-transaction.bin> <image-sha256-hex>\n",
			argv[0]);
		return 2;
	}
	fd = open(argv[1], O_RDONLY | O_CLOEXEC);
	if (fd < 0 || fstat(fd, &status)) {
		fprintf(stderr, "cannot open %s\n", argv[1]);
		return 2;
	}
	transaction_bytes = (size_t)status.st_size;
	transaction = malloc(transaction_bytes);
	if (!transaction ||
	    read(fd, transaction, transaction_bytes) !=
		    (ssize_t)transaction_bytes) {
		fprintf(stderr, "cannot read %s\n", argv[1]);
		return 2;
	}
	close(fd);
	if (strlen(argv[2]) != EBPFOS_SHA256_SIZE * 2) {
		fprintf(stderr, "image digest must be 64 hex characters\n");
		return 2;
	}
	for (index = 0; index < EBPFOS_SHA256_SIZE; index++) {
		char byte[3] = { argv[2][index * 2], argv[2][index * 2 + 1], 0 };

		image_digest[index] = (unsigned char)strtoul(byte, NULL, 16);
	}

	/* Positive: the transaction a real run published is admitted. */
	expect("published transaction", duplicate(), 0);

	cpu_a = find_kind(EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_CPU, 0);
	cpu_b = find_kind(EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_CPU, 1);
	apic = find_kind(EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_APIC_TIMER, 0);
	uart = find_kind(EBPFOS_RUNTIME_SUCCESSOR_ROOT_KIND_UART_PIO, 0);
	if (cpu_a == RECORDS || cpu_b == RECORDS || apic == RECORDS ||
	    uart == RECORDS) {
		fprintf(stderr, "the transaction lacks the expected kinds\n");
		return 2;
	}

	/* Two CPU roots naming different CPU-entry components is a mismatched
	 * member, not four entries into one component.
	 */
	copy = duplicate();
	record_at(copy, cpu_b)->component_identity[0] ^= 0xff;
	expect("cpu component mismatch", copy, -1);

	/* Same for the descriptor the CPU roots share. */
	copy = duplicate();
	record_at(copy, cpu_b)->descriptor_identity[3] ^= 0xff;
	expect("cpu descriptor mismatch", copy, -1);

	/* Two roots claiming one identity is an aliased member. */
	copy = duplicate();
	memcpy(record_at(copy, cpu_b)->root_identity,
	       record_at(copy, cpu_a)->root_identity, EBPFOS_SHA256_SIZE);
	expect("aliased root identity", copy, -1);

	/* The APIC-timer and UART providers are different components. */
	copy = duplicate();
	memcpy(record_at(copy, uart)->component_identity,
	       record_at(copy, apic)->component_identity, EBPFOS_SHA256_SIZE);
	expect("apic and uart share one component", copy, -1);

	/* A provider may not impersonate the CPU-entry component either. */
	copy = duplicate();
	memcpy(record_at(copy, apic)->component_identity,
	       record_at(copy, cpu_a)->component_identity, EBPFOS_SHA256_SIZE);
	expect("apic impersonates the cpu component", copy, -1);

	/* The pre-existing checks still hold: a zeroed identity and a wrong
	 * operand are refused, so the new checks did not replace them.
	 */
	copy = duplicate();
	memset(record_at(copy, cpu_a)->root_identity, 0, EBPFOS_SHA256_SIZE);
	expect("zeroed root identity", copy, -1);

	copy = duplicate();
	record_at(copy, cpu_a)->operands[0] ^= 0x1000;
	expect("wrong cpu entry operand", copy, -1);

	if (failures) {
		fprintf(stderr, "%u publication provider-set checks failed\n",
			failures);
		return 1;
	}
	printf("EBPFOS_PUBLICATION_PROVIDER_SET_PASS records=%u negatives=7\n",
	       RECORDS);
	return 0;
}
