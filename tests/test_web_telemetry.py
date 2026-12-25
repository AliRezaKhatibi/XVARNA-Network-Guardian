import unittest
import json
from guardian.web_telemetry import summarize

class WebTelemetryTests(unittest.TestCase):
    def test_aggregation_and_privacy(self):
        rows = [json.dumps({'timestamp': t, 'status': 200, 'ip': 'secret', 'url': '/private'}) for t in ['2026-01-01T00:00:01Z','2026-01-01T01:00:59+01:00']]
        result = summarize(rows)
        self.assertEqual(result['accepted'], 2)
        self.assertEqual(result['windows'][0]['count'], 2)
        self.assertNotIn('secret', str(result))
        self.assertNotIn('/private', str(result))
    def test_invalid(self):
        rows = ['bad', '[]', '{}', 'x'*65537] + [json.dumps({'timestamp':'2026-01-01T00:00:00Z','status':s}) for s in [True, '200', 600, 99]]
        self.assertEqual(summarize(rows)['rejected'], len(rows))
    def test_timezone_required(self):
        self.assertEqual(summarize(['{"timestamp":"2026-01-01T00:00:00","status":200}'])['rejected'],1)
    def test_empty(self):
        self.assertEqual(summarize([]), {'accepted':0,'rejected':0,'windows':[]})
