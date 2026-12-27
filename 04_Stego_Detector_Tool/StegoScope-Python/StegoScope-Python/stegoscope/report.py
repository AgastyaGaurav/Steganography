"""Safe JSON and spreadsheet-compatible CSV export."""
import csv
import io
import json
from datetime import datetime, timezone


def report_json(results):
    return json.dumps({"tool":"StegoScope Python","generated_at":datetime.now(timezone.utc).isoformat(),
                       "notice":"Heuristic evidence, not a calibrated probability or proof of absence.",
                       "images":results},ensure_ascii=False,indent=2)


def _safe(value):
    if value is None:return ""
    value=str(value)
    if value.startswith(("=","+","-","@","\t","\r")): return "'"+value
    return value


def report_csv(results):
    out=io.StringIO(newline="")
    writer=csv.writer(out)
    writer.writerow(["Filename","Format","Dimensions","Status","Signal","Candidate types","Recovered text","Decoded content","Notes","Metadata","Warnings","SHA-256"])
    for r in results:
        c=r.get("candidates",[])
        m=r.get("metadata",[])
        row=[r["filename"],r.get("format")," × ".join(map(str,r.get("dimensions") or [])),r["status"],r.get("signal"),
             "; ".join(x["kind"] for x in c),
             "\n---\n".join(x.get("text",x.get("hex_preview","")) for x in c),
             "\n---\n".join(x.get("decoded_text",x.get("decoded_hex","")) for x in c),
             "; ".join(x["rationale"]+" "+x["note"] for x in c),
             "\n".join(x["key"]+": "+x["text"] for x in m),
             "; ".join(r.get("warnings",[])),r.get("sha256")]
        writer.writerow([_safe(x) for x in row])
    return out.getvalue()
