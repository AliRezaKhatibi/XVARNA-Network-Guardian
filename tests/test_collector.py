import json
import os
import tempfile
import unittest
from pathlib import Path
from guardian.adapters import adapt
from guardian.collector import connect,poll,report,MAX_LINE
from guardian.dashboard import render

class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.log=self.root/"input.jsonl"
        self.log.write_bytes(b"")
        self.db=self.root/"events.sqlite"
        self.conn=connect(self.db)
        self.conf={"sources":[{"id":"test","site":"lab","kind":"zeek","path":str(self.log)}],"batch_chunks":200,"max_events":100}
        self.record=b'{"ts":12345,"orig_bytes":12,"resp_bytes":30,"payload":"private"}\n'
    def tearDown(self):
        self.conn.close();self.temp.cleanup()
    def test_native_warden(self):
        row={"schema_version":"warden.host-finding.v1","source":"warden","event_time_unix_ms":100001,"event_type":"endpoint:listen","severity":"high","summary":"private"}
        self.assertEqual(adapt(row,"warden-v1","lab")["ts"],100.001)
        self.assertNotIn("summary",adapt(row,"warden-v1","lab"))
    def test_suricata(self):
        row={"timestamp":"2026-12-23T12:30:45+00:00","event_type":"flow","flow":{"bytes_toserver":1,"bytes_toclient":2}}
        self.assertEqual(adapt(row,"suricata-flow","lab")["orig_bytes"],1)
        self.assertIsNone(adapt({"event_type":"stats"},"suricata-flow","lab"))
        row["timestamp"]="2026-12-23T12:30:45"
        with self.assertRaises(ValueError):adapt(row,"suricata-flow","lab")
    def test_restart_no_duplicate(self):
        self.log.write_bytes(self.record*2)
        poll(self.conn,self.conf);self.conn.close();self.conn=connect(self.db)
        poll(self.conn,self.conf)
        r=report(self.conn);self.assertEqual(r["retained"],2);self.assertNotIn("private",json.dumps(r))
    def test_partial_and_invalid(self):
        self.log.write_bytes(b'bad\n'+self.record[:-1]);poll(self.conn,self.conf)
        self.assertEqual(report(self.conn)["retained"],0)
        with self.log.open("ab") as f:f.write(b"\n")
        poll(self.conn,self.conf);r=report(self.conn)
        self.assertEqual((r["retained"],r["sources"][0]["rejected"]),(1,1))
    def test_oversized(self):
        self.log.write_bytes(b"x"*(MAX_LINE*2)+b"\n"+self.record)
        poll(self.conn,self.conf);r=report(self.conn)
        self.assertEqual((r["retained"],r["sources"][0]["rejected"]),(1,1))
    def test_missing_and_rotation(self):
        self.log.write_bytes(self.record);poll(self.conn,self.conf)
        self.log.rename(self.root/"rotated");poll(self.conn,self.conf)
        self.assertEqual(report(self.conn)["sources"][0]["state"],"unavailable")
        self.log.write_bytes(self.record);poll(self.conn,self.conf)
        r=report(self.conn);self.assertEqual(r["retained"],2);self.assertEqual(r["sources"][0]["rotations"],1)
    def test_retention_and_batch(self):
        self.log.write_bytes(self.record*130);self.conf["batch_chunks"]=65
        poll(self.conn,self.conf);self.assertEqual(report(self.conn)["retained"],65)
        poll(self.conn,self.conf);r=report(self.conn)
        self.assertEqual(r["retained"],100);self.assertEqual(r["retention_removed"],30);self.assertEqual(r["sources"][0]["accepted"],130)
    def test_symlink_refused(self):
        if not hasattr(os,"O_NOFOLLOW"):self.skipTest("platform lacks O_NOFOLLOW")
        dest=self.root/"real";dest.write_bytes(self.record);self.log.unlink();self.log.symlink_to(dest)
        poll(self.conn,self.conf);self.assertEqual(report(self.conn)["sources"][0]["state"],"unavailable")
    def test_config_binding(self):
        poll(self.conn,self.conf);self.conf["sources"][0]["site"]="other"
        with self.assertRaises(ValueError):poll(self.conn,self.conf)
    def test_dashboard_escape(self):
        self.log.write_bytes(self.record);poll(self.conn,self.conf);r=report(self.conn)
        r["sources"][0]["id"]="<script>alert(1)</script>"
        html=render(r);self.assertNotIn("<script>",html);self.assertIn("&lt;script&gt;",html)
