// SPDX-License-Identifier: MIT
/* The stage's continuation check, driven over real and mutated images.
 *
 * The donor contract says where the continuation manifest segment is, how big
 * it is, which session it was built for and which providers it publishes.  The
 * image carries the segment.  validate_continuation() is what decides the two
 * agree, and it runs before the first ioctl, so a refusal leaves the old epoch
 * standing.
 *
 * The validator is compiled from the stage's own source with its entry point
 * renamed, so the shipping code path answers.
 */
#define main ebpfos_selfhost_stage_main
#include "ebpfos-selfhost-stage.c"
#undef main

#include <stdlib.h>

#define SEGMENT_OFFSET EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET
#define SEGMENT_BYTES EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES

static unsigned failures;

/* An image whose segment carries exactly what the contract names. */
static unsigned char *conforming_image(void)
{
	unsigned char *image = calloc(1, EBPFOS_SUCCESSOR_IMAGE_BYTES);
	unsigned char *segment;
	uint32_t edges = EBPFOS_SUCCESSOR_CONTINUATION_EDGES;
	uint32_t version = 1;

	if (!image) {
		fprintf(stderr, "out of memory\n");
		exit(2);
	}
	segment = image + SEGMENT_OFFSET;
	memcpy(segment, &version, sizeof(version));
	memcpy(segment + CONTINUATION_HEADER_EDGE_OFFSET, &edges, sizeof(edges));
	memcpy(segment + CONTINUATION_HEADER_SESSION_OFFSET,
	       ebpfos_successor_continuation_session_digest, EBPFOS_SHA256_SIZE);
	return image;
}

static void expect(const char *what, unsigned char *image, int wanted)
{
	int seen = validate_continuation(image);

	if (seen != wanted) {
		fprintf(stderr, "FAIL %s: validate_continuation=%d wanted=%d\n",
			what, seen, wanted);
		failures++;
	}
	free(image);
}

int main(void)
{
	unsigned char *image;

	/* The contract and the image agree. */
	expect("conforming image", conforming_image(), 0);

	/* A segment left behind by another image names another session. */
	image = conforming_image();
	image[SEGMENT_OFFSET + CONTINUATION_HEADER_SESSION_OFFSET] ^= 0xff;
	expect("session digest from another program set", image, -1);

	/* Every byte of the session digest is compared, not just the first. */
	image = conforming_image();
	image[SEGMENT_OFFSET + CONTINUATION_HEADER_SESSION_OFFSET +
	      EBPFOS_SHA256_SIZE - 1] ^= 0x01;
	expect("last session byte differs", image, -1);

	/* The segment must agree with the contract on how many crossings it
	 * authenticates.
	 */
	image = conforming_image();
	image[SEGMENT_OFFSET + CONTINUATION_HEADER_EDGE_OFFSET] ^= 0x7f;
	expect("edge count differs", image, -1);

	/* A zeroed segment is the shape an image that never placed one has. */
	image = calloc(1, EBPFOS_SUCCESSOR_IMAGE_BYTES);
	if (!image) {
		fprintf(stderr, "out of memory\n");
		return 2;
	}
	expect("no manifest placed", image, -1);

	if (failures) {
		fprintf(stderr, "%u continuation checks failed\n", failures);
		return 1;
	}
	printf("EBPFOS_CONTINUATION_SEGMENT_PASS providers=%u edges=%u "
	       "segment_bytes=%llu\n",
	       EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS,
	       EBPFOS_SUCCESSOR_CONTINUATION_EDGES,
	       (unsigned long long)SEGMENT_BYTES);
	return 0;
}
