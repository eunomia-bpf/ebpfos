"""Compare conserved operations while retaining nondeterministic tickets in raw."""
import csv
import io


def raced_operation(operation):
    sequence = int(operation) & 0xffffffff
    return (1002 <= sequence <= 1023 and (sequence - 1002) % 3 == 0) or 4002 <= sequence <= 4009


def projected_rows(name, text):
    records = list(csv.DictReader(io.StringIO(text)))
    if name in ('arrivals.csv', 'operations.csv'):
        for record in records:
            if raced_operation(record['operation']):
                assert int(record['acceptance']) > 0
                record['acceptance'] = 'opaque producer ticket'
                if name == 'arrivals.csv':
                    value = bytearray.fromhex(record['complete_record'])
                    assert len(value) == 48
                    value[24:32] = bytes(8)
                    record['complete_record'] = value.hex()
    if name == 'defer-states.csv':
        for record in records:
            for field in ('record_before', 'record_after'):
                value = bytearray.fromhex(record[field])
                assert len(value) == 48
                operation = int.from_bytes(value[16:24], 'little')
                if raced_operation(operation):
                    assert int.from_bytes(value[24:32], 'little') > 0
                    value[24:32] = bytes(8)
                    record[field] = value.hex()
    if name == 'retention-commands.csv':
        for record in records:
            value = bytearray.fromhex(record['complete_arrivals'])
            assert len(value) == 144
            for offset in (0,48,96):
                operation = int.from_bytes(value[offset+16:offset+24], 'little')
                if raced_operation(operation):
                    assert int.from_bytes(value[offset+24:offset+32], 'little') > 0
                    value[offset+24:offset+32] = bytes(8)
            record['complete_arrivals'] = value.hex()
    return records
