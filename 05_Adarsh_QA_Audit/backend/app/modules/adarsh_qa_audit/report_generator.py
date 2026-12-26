"""Automated test runner & multi-format report generator (JSON, Markdown, HTML)."""
from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
BACKEND_DIR = PROJECT_ROOT / "backend"
REPORTS_DIR = PROJECT_ROOT / "reports"


def generate_reports() -> dict:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    xml_path = REPORTS_DIR / "junit_results.xml"

    cmd = [
        sys.executable, "-m", "pytest",
        str(BACKEND_DIR / "tests"),
        "-v",
        f"--junitxml={xml_path}",
    ]
    proc = subprocess.run(cmd, cwd=str(BACKEND_DIR), capture_output=True, text=True)

    tests = []
    passed = failed = skipped = errors = 0
    if xml_path.exists():
        tree = ET.parse(xml_path)
        root = tree.getroot()
        for tc in root.iter("testcase"):
            classname = tc.attrib.get("classname", "")
            name = tc.attrib.get("name", "")
            t_sec = float(tc.attrib.get("time", "0"))
            failure = tc.find("failure")
            error = tc.find("error")
            skip = tc.find("skipped")
            if failure is not None:
                st = "FAIL"
                msg = (failure.attrib.get("message", "") or failure.text or "")[:300]
                failed += 1
            elif error is not None:
                st = "ERROR"
                msg = (error.attrib.get("message", "") or error.text or "")[:300]
                errors += 1
            elif skip is not None:
                st = "SKIPPED"
                msg = skip.attrib.get("message", "")
                skipped += 1
            else:
                st = "PASS"
                msg = "Passed all assertions."
                passed += 1
            tests.append({
                "module": classname,
                "test_name": name,
                "status": st,
                "duration_seconds": round(t_sec, 3),
                "details": msg,
            })

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(tests),
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "exit_code": proc.returncode,
        "pass_rate_pct": round((passed / max(1, len(tests))) * 100, 1),
        "tests": tests,
    }

    # JSON report
    json_path = REPORTS_DIR / "test_report.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Separate acceptance test summary
    acc = [t for t in tests if "test_acceptance" in t["module"]]
    (REPORTS_DIR / "acceptance_results.json").write_text(json.dumps({
        "generated_at": summary["generated_at"],
        "acceptance_tests": acc,
        "all_passed": all(t["status"] == "PASS" for t in acc) and len(acc) == 8,
    }, indent=2), encoding="utf-8")

    # Markdown report
    md_lines = [
        "# NEXUS Automated Testing & Acceptance Report",
        "",
        f"- **Generated At (UTC):** {summary['generated_at']}",
        f"- **Total Tests:** {summary['total']} | **Passed:** {summary['passed']} | **Failed:** {summary['failed']} | **Errors:** {summary['errors']}",
        f"- **Pass Rate:** {summary['pass_rate_pct']}%",
        "",
        "## Test Results",
        "",
        "| # | Suite | Test Name | Status | Duration (s) | Details |",
        "|---|---|---|---|---|---|",
    ]
    for idx, t in enumerate(tests, 1):
        md_lines.append(f"| {idx} | `{t['module']}` | `{t['test_name']}` | **{t['status']}** | {t['duration_seconds']} | {t['details']} |")
    (REPORTS_DIR / "test_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # HTML report
    rows_html = "\n".join(
        f"<tr><td>{i}</td><td><code>{t['module']}</code></td><td><code>{t['test_name']}</code></td>"
        f"<td><span class='badge {t['status'].lower()}'>{t['status']}</span></td>"
        f"<td>{t['duration_seconds']}s</td><td>{t['details']}</td></tr>"
        for i, t in enumerate(tests, 1)
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><title>NEXUS Automated Test Report</title>
<style>
  body {{ font-family: Inter, system-ui, sans-serif; background: #0b1220; color: #e2e8f0; margin: 0; padding: 32px; }}
  .wrap {{ max-width: 1180px; margin: auto; }}
  h1 {{ color: #60a5fa; margin-bottom: 6px; }}
  .meta {{ color: #94a3b8; margin-bottom: 24px; }}
  .cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 28px; }}
  .card {{ background: #111c33; border: 1px solid #1e2d4d; border-radius: 10px; padding: 18px; }}
  .card .label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; }}
  .card .val {{ font-size: 28px; font-weight: 700; margin-top: 6px; }}
  table {{ width: 100%; border-collapse: collapse; background: #111c33; border-radius: 10px; overflow: hidden; }}
  th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid #1e2d4d; font-size: 13px; }}
  th {{ background: #162442; color: #cbd5e1; }}
  .badge {{ padding: 4px 10px; border-radius: 999px; font-weight: 600; font-size: 11px; }}
  .badge.pass {{ background: rgba(16,185,129,0.2); color: #34d399; }}
  .badge.fail, .badge.error {{ background: rgba(239,68,68,0.2); color: #f87171; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>NEXUS – Automated Testing &amp; Acceptance Report</h1>
  <div class="meta">Generated: {summary['generated_at']} | Pytest Exit Code: {summary['exit_code']}</div>
  <div class="cards">
    <div class="card"><div class="label">Total Tests</div><div class="val">{summary['total']}</div></div>
    <div class="card"><div class="label">Passed</div><div class="val" style="color:#34d399">{summary['passed']}</div></div>
    <div class="card"><div class="label">Failed / Errors</div><div class="val" style="color:{'#f87171' if (summary['failed']+summary['errors']) else '#34d399'}">{summary['failed']+summary['errors']}</div></div>
    <div class="card"><div class="label">Pass Rate</div><div class="val" style="color:#60a5fa">{summary['pass_rate_pct']}%</div></div>
  </div>
  <table>
    <thead><tr><th>#</th><th>Suite</th><th>Test</th><th>Status</th><th>Time</th><th>Details</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
</body>
</html>"""
    (REPORTS_DIR / "test_report.html").write_text(html, encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = generate_reports()
    print(f"Tests: {res['passed']}/{res['total']} passed ({res['pass_rate_pct']}%) | exit={res['exit_code']}")
    sys.exit(res["exit_code"])
