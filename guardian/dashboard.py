"""Local static bilingual summary; no remote assets, scripts or telemetry."""
from html import escape
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import os

def _e(value):
    return escape(str(value if value is not None else "—"),quote=True)

def _time(ts):
    if ts is None:return "—"
    return datetime.fromtimestamp(ts,timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

def render(report):
    sources=report["sources"]; recent=report["recent"]
    def td(v): return "<td>"+_e(v)+"</td>"
    src="".join("<tr>"+"".join(td(s[k]) for k in ("id","kind","site","state","accepted","rejected","skipped","rotations","errors","lag_bytes"))+td(_time(s["last_poll"]))+"</tr>" for s in sources)
    events="".join("<tr>"+td(_time(r["data"]["ts"]))+td(r["source_id"])+td(r["data"]["kind"])+td(r["data"].get("event_type","flow"))+td(r["data"].get("severity","—"))+td(r["data"].get("orig_bytes","—"))+td(r["data"].get("resp_bytes","—"))+"</tr>" for r in recent)
    total=sum(x["accepted"] for x in sources);rejected=sum(x["rejected"] for x in sources);errors=sum(x["errors"] for x in sources)
    maximum=max([s["accepted"] for s in sources]+[1])
    bars="".join('<div class="brow"><span>'+_e(s["id"])+'</span><div class="track"><div class="bar" style="width:'+str(round(100*s["accepted"]/maximum,2))+'%"></div></div><b>'+_e(s["accepted"])+'</b></div>' for s in sources)
    cards="".join('<article><small>'+label+'</small><strong>'+_e(n)+'</strong></article>' for label,n in
                  [("رویداد دریافت‌شده · Accepted",total),("موجود در پایگاه · Retained",report["retained"]),("نامعتبر · Rejected",rejected),("خطای خواندن · Read errors",errors)])
    behavioral=""
    if "behavioral_snapshot" in report:
        b=report["behavioral_snapshot"]; w=b["windows"]
        scored="".join("<tr>"+td(_time(x["minute"]*60))+td(f'{x["score"]:.2f}')+td("Review" if x["alert"] else "Below threshold")+"</tr>" for x in reversed(w[-100:]))
        behavioral='<section><h2>انحراف رفتاری | Behavioral snapshot</h2><p class="note">منبع: '+_e(b["source"])+' · پنجره‌های موقت '+_e(len(w))+' · نیازمند بررسی '+_e(sum(x["alert"] for x in w))+' · از داده‌های موجود، بدون ادعای پوشش کامل.</p><div class="scroll"><table><thead><tr><th>UTC minute</th><th>Robust score</th><th>Review state</th></tr></thead><tbody>'+scored+'</tbody></table></div></section>'
    return '''<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>XVARNA Network Guardian | Local Summary</title><style>
*{box-sizing:border-box}html{font-family:Tahoma,Arial,sans-serif;background:#f3f6f1;color:#173c36}body{margin:0}header{background:#123a36;color:#fff;padding:26px 5vw;border-bottom:5px solid #c9ab6a}header h1{font-size:clamp(22px,3vw,34px);margin:0 0 8px}header p{margin:0;color:#d9ebe1}main{max-width:1450px;margin:auto;padding:28px 4vw}section{margin-bottom:24px;padding:20px;background:#fff;border:1px solid #dde7df;border-radius:16px;box-shadow:0 4px 16px #163c3110}h2{font-size:20px;margin-top:0;font-weight:700}small{color:#52786c}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:14px;margin-bottom:24px}.cards article{padding:18px;border:1px solid #dde7df;border-radius:14px;background:#fff}.cards strong{display:block;font:700 33px Arial;margin-top:10px;color:#186d56;direction:ltr;text-align:right}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;direction:ltr;text-align:left;font-size:13px}th,td{padding:10px;border-bottom:1px solid #e9eee9;white-space:nowrap}th{background:#edf5ee;color:#285046}tr:nth-child(even){background:#fafcf9}.note{line-height:1.75;color:#4b6a60;font-size:14px}.brow{display:grid;grid-template-columns:140px 1fr 70px;gap:12px;align-items:center;margin:10px 0;direction:ltr}.track{background:#e8f0e9;border-radius:6px;overflow:hidden;height:18px}.bar{height:100%;background:#22906e}footer{color:#52786c;text-align:center;padding:15px}.tag{display:inline-block;background:#d3b878;color:#1a3b33;font-size:13px;border-radius:20px;padding:6px 12px;margin:12px 0}</style>
<header><h1>نگهبان شبکه | XVARNA Network Guardian</h1><p>پایش مشاهده‌محور · Local telemetry summary</p><div class="tag">نمونه پژوهشی / Research prototype</div></header>
<main><p class="note">آخرین گزارش: '''+_e(_time(report["generated_unix"]))+''' · این صفحه فقط وضعیت فایل و داده‌های دریافت‌شده را نشان می‌دهد، نه پوشش حسگر یا تشخیص قطعی حمله.</p>
<div class="cards">'''+cards+'''</div><section><h2>حجم دریافت به تفکیک منبع | Accepted by source</h2>'''+(bars or '<p>هنوز داده‌ای ثبت نشده است.</p>')+'''</section>
<section><h2>سلامت مسیر جمع‌آوری | Collector health</h2><p class="note">تغییر فایل و خطا گزارش می‌شود؛ حذف ناشی از سیاست نگهداری: '''+_e(report["retention_removed"])+'''</p><div class="scroll"><table><thead><tr><th>ID</th><th>Kind</th><th>Site</th><th>State</th><th>Accepted</th><th>Rejected</th><th>Skipped</th><th>Rotation</th><th>Errors</th><th>Lag bytes</th><th>Last poll</th></tr></thead><tbody>'''+src+'''</tbody></table></div></section>
<section><h2>آخرین رویدادهای حداقلی | Recent minimized events</h2><div class="scroll"><table><thead><tr><th>Time UTC</th><th>Source</th><th>Kind</th><th>Observation</th><th>Severity</th><th>Origin bytes</th><th>Reply bytes</th></tr></thead><tbody>'''+events+'''</tbody></table></div></section>'''+behavioral+'''
<p class="note">مقادیر بایت بین منابع الزاماً قابل مقایسه نیستند. ناهنجاری، یک مشاهده است و معادل حادثه تأییدشده نیست. فایل گزارش را در محل خصوصی نگه دارید.</p></main><footer>XVARNA · Observe first · Offline local report</footer></html>'''

def write_dashboard(path,report):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Caller controls directory. Atomic replacement, owner-only temp.
    fd,tmp=tempfile.mkstemp(prefix=".xng-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(render(report));f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
