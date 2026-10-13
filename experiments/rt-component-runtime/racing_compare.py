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
    return records
