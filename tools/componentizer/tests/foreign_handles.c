// SPDX-License-Identifier: GPL-2.0
struct device { unsigned long id; };
struct metadata { unsigned int tag; };
struct packet {
	struct device *device;
	unsigned int bytes;
	struct metadata meta;
};
extern void consume(struct packet *packet);

unsigned long transmit(struct packet *packet)
{
	unsigned long id = packet->device->id;
	unsigned int bytes = packet->bytes;

	consume(packet);
	return id + bytes;
}

unsigned int length_at(struct packet *packets, unsigned int index)
{
	return packets[index].bytes;
}

unsigned int tag_of(struct packet *packet)
{
	return packet->meta.tag;
}
