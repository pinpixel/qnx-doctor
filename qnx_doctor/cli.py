"""qnx-doctor CLI: scan | scaffold | report."""
import argparse, html, json, pathlib, sys
from .rules import lint_source, qnx_evidence
from .buildfile import validate_buildfile
from .scaffold import scaffold

SRC_EXT = {".c",".h",".cpp",".cc",".hpp"}

def scan(root):
    root = pathlib.Path(root); findings=[]; evidence={}; files=0
    for p in sorted(root.rglob("*")):
        if p.is_dir() or ".git" in p.parts: continue
        if p.suffix in SRC_EXT:
            text=p.read_text(errors="ignore"); files+=1
            rel=str(p.relative_to(root))
            findings += [f.to_dict() for f in lint_source(rel, text)]
            ev=qnx_evidence(text)
            if ev: evidence[rel]=ev
        elif p.name in ("buildfile",) or p.suffix==".build":
            text=p.read_text(errors="ignore"); files+=1
            findings += [f.to_dict() for f in validate_buildfile(str(p.relative_to(root)), text)]
        elif p.name in ("Makefile","common.mk") or p.suffix==".mk":
            text=p.read_text(errors="ignore")
            if "qcc" in text or "QNX" in text or "ntoaarch64" in text:
                evidence[str(p.relative_to(root))]=["QNX toolchain (qcc)"]
    score = max(0, 100 - 15*sum(1 for f in findings if f["severity"]=="error")
                     - 5*sum(1 for f in findings if f["severity"]=="warning")
                     - 1*sum(1 for f in findings if f["severity"]=="info"))
    return {"project":str(root),"files_scanned":files,"qnx_evidence":evidence,
            "findings":findings,"realtime_score":score,
            "verdict": ("QNX-targeting project" if evidence else "No QNX evidence found")}

def html_report(data):
    rows="".join(f"<tr><td>{html.escape(f['severity'])}</td><td>{f['rule']}</td>"
                 f"<td>{html.escape(f['file'])}:{f['line']}</td><td>{html.escape(f['message'])}"
                 f"<br><em>{html.escape(f['fix'])}</em></td></tr>" for f in data["findings"])
    ev="".join(f"<li><code>{html.escape(k)}</code>: {html.escape(', '.join(v))}</li>"
               for k,v in data["qnx_evidence"].items())
    return f"""<!doctype html><meta charset=utf-8><title>qnx-doctor report</title>
<style>body{{font-family:system-ui;margin:2rem;background:#0b1220;color:#e6edf3}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #334;padding:.5rem;text-align:left}}
.score{{font-size:3rem;font-weight:800}}</style>
<h1>qnx-doctor report</h1><p>{html.escape(data['project'])} — {data['verdict']}</p>
<div class=score>{data['realtime_score']}/100</div><p>Real-time hygiene score (heuristic)</p>
<h2>QNX evidence</h2><ul>{ev or '<li>none</li>'}</ul>
<h2>Findings ({len(data['findings'])})</h2><table><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Finding &amp; fix</th></tr>{rows}</table>"""

def main(argv=None):
    ap=argparse.ArgumentParser(prog="qnx-doctor", description="Host-side doctor for QNX 8.0 projects")
    sub=ap.add_subparsers(dest="cmd", required=True)
    s=sub.add_parser("scan"); s.add_argument("path"); s.add_argument("--json",action="store_true"); s.add_argument("--html",metavar="FILE")
    sc=sub.add_parser("scaffold"); sc.add_argument("name"); sc.add_argument("--out",default=".")
    a=ap.parse_args(argv)
    if a.cmd=="scaffold":
        print("\n".join(scaffold(pathlib.Path(a.out)/a.name, a.name))); return 0
    data=scan(a.path)
    if a.html: pathlib.Path(a.html).write_text(html_report(data)); print(f"wrote {a.html}")
    if a.json: print(json.dumps(data,indent=2))
    else:
        print(f"{data['verdict']} | files={data['files_scanned']} | score={data['realtime_score']}/100")
        for k,v in data["qnx_evidence"].items(): print(f"  evidence {k}: {', '.join(v)}")
        for f in data["findings"]:
            print(f"  [{f['severity']}] {f['rule']} {f['file']}:{f['line']} {f['message']}")
            print(f"      fix: {f['fix']}")
    return 1 if any(f["severity"]=="error" for f in data["findings"]) else 0

if __name__=="__main__": sys.exit(main())
