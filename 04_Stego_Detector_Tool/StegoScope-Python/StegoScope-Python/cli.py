"""Command-line batch analysis for automation and offline testing."""
import argparse
from pathlib import Path
from stegoscope.analyzer import analyze_path, MAX_FILES
from stegoscope.report import report_json, report_csv


def main():
    parser=argparse.ArgumentParser(description="StegoScope: inspect image files")
    parser.add_argument("images",nargs="+",help="Image file paths or a directory")
    parser.add_argument("--deep",action="store_true",help="Extended channel/bit-plane scan")
    parser.add_argument("--json",type=Path,help="Save detailed JSON report")
    parser.add_argument("--csv",type=Path,help="Save CSV report")
    args=parser.parse_args()
    files=[]
    for name in args.images:
        path=Path(name)
        if path.is_dir():
            files.extend(p for p in sorted(path.iterdir()) if p.suffix.lower() in {".png",".bmp",".jpeg",".jpg",".webp",".gif"} and p.is_file())
        else:
            files.append(path)
    results=[]
    for p in files[:MAX_FILES]:
        try: r=analyze_path(p,args.deep)
        except OSError as exc: r={"filename":str(p),"status":"Error","signal":None,"reason":str(exc),"candidates":[],"metadata":[],"warnings":[]}
        results.append(r)
        kind=", ".join(c["kind"] for c in r.get("candidates",[])) or "—"
        print(f"{r['filename']} | {r['status']} | {r.get('signal')} | {kind}")
    if args.json: args.json.write_text(report_json(results),encoding="utf-8")
    if args.csv: args.csv.write_text(report_csv(results),encoding="utf-8-sig")
    if len(files)>MAX_FILES: print(f"Only first {MAX_FILES} files inspected.")

if __name__=="__main__": main()
