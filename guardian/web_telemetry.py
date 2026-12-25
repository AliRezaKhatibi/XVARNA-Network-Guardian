"""Privacy-minimized, offline HTTP access log aggregation."""
import json
from collections import Counter
from datetime import datetime, timezone

MAX_LINE = 65536

def summarize(lines):
    """Consume JSON access logs; retain only aggregate minute/status counts.

    Expected fields: timestamp (ISO 8601 with offset), status (HTTP integer).
    No URL, IP, cookie, header or request body is retained.
    """
    counts = Counter()
    rejected = 0
    for line in lines:
        try:
            if len(line) > MAX_LINE:
                raise ValueError('oversize')
            record = json.loads(line)
            status = record['status']
            if type(status) is not int or not 100 <= status <= 599:
                raise ValueError('status')
            stamp = datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                raise ValueError('timezone required')
            minute = stamp.astimezone(timezone.utc).replace(second=0, microsecond=0).isoformat()
            counts[(minute, status // 100)] += 1
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
            rejected += 1
    return {'accepted': sum(counts.values()), 'rejected': rejected, 'windows': [{'minute': m, 'status_class': f'{s}xx', 'count': n} for (m,s),n in sorted(counts.items())]}
