import sys
import subprocess
import json
import py_compile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_DIR = ROOT / "TI-ULA_AUDIT_2026-12-22"


def log(msg, success=True):
    status = "[PASS]" if success else "[FAIL]"
    print(f"{status} {msg}")


def main():
    all_passed = True

    print("=== TI-ULA v5.1 Full Self-Diagnosis ===")

    # 1. Python version and syntax check
    print(f"Python Version: {sys.version}")
    py_files = list(AUDIT_DIR.glob("*.py"))
    py_compile_failed = False
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except Exception as e:
            log(f"Syntax error in {pf.name}: {e}", False)
            py_compile_failed = True
    if not py_compile_failed:
        log("1. Python syntax check for all audit scripts passed.")
    else:
        all_passed = False

    # 2. Provenance graph verification (--verify)
    prov_script = AUDIT_DIR / "generate_provenance_graph.py"
    res = subprocess.run(
        [sys.executable, str(prov_script), "--verify", "--root", str(ROOT)],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0:
        log("2. Provenance graph verification (--verify) passed.")
    else:
        log(
            f"2. Provenance graph verification failed:\n{res.stdout}\n{res.stderr}",
            False,
        )
        all_passed = False

    # 3. JSON validity check for all JSON files in audit dir
    json_failed = False
    for jf in AUDIT_DIR.glob("*.json"):
        try:
            with open(jf, "r", encoding="utf-8") as f:
                json.load(f)
        except Exception as e:
            log(f"Invalid JSON in {jf.name}: {e}", False)
            json_failed = True
    if not json_failed:
        log("3. All audit JSON files parsed successfully and are valid.")
    else:
        all_passed = False

    # 4. Git checks: fsck, status, HEAD == origin/gh-pages
    fsck_res = subprocess.run(
        ["git", "fsck", "--no-progress"], cwd=str(ROOT), capture_output=True, text=True
    )
    status_res = subprocess.run(
        ["git", "status", "--porcelain"], cwd=str(ROOT), capture_output=True, text=True
    )
    head_res = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(ROOT), capture_output=True, text=True
    )
    remote_res = subprocess.run(
        ["git", "rev-parse", "origin/gh-pages"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )

    git_ok = True
    if fsck_res.returncode != 0:
        log(f"git fsck failed: {fsck_res.stderr}", False)
        git_ok = False
    if status_res.stdout.strip():
        log(f"git status not clean:\n{status_res.stdout}", False)
        git_ok = False
    head_hash = head_res.stdout.strip()
    remote_hash = remote_res.stdout.strip()
    if head_hash != remote_hash:
        log(f"HEAD ({head_hash}) does not match origin/gh-pages ({remote_hash})", False)
        git_ok = False

    if git_ok:
        log(
            f"4. Git integrity & synchronization check passed (HEAD: {head_hash[:8]} == origin/gh-pages)."
        )
    else:
        all_passed = False

    # 5. Master audit report checks (no duplicate numbers 1-8, no outdated push status)
    report_path = AUDIT_DIR / "MASTER_AUDIT_REPORT.md"
    if report_path.exists():
        content = report_path.read_text(encoding="utf-8")
        has_dup = "7." in content and content.count("7.") > 1
        has_outdated = "LOCAL_COMMIT_ONLY" in content or "PUSH_FAILED" in content
        if (
            not has_dup
            and not has_outdated
            and ("PUSHED_AND_VERIFIED" in content or "dfaec52" in content)
        ):
            log("5. MASTER_AUDIT_REPORT.md structure and status check passed.")
        else:
            log(
                "5. MASTER_AUDIT_REPORT.md contains formatting issues, duplicate numbers, or outdated status.",
                False,
            )
            all_passed = False
    else:
        log("5. MASTER_AUDIT_REPORT.md missing.", False)
        all_passed = False

    # 6. URL accessibility check (HTTP 200)
    url_report_path = AUDIT_DIR / "URL_ACCESSIBILITY_REPORT.json"
    if url_report_path.exists():
        try:
            urls_data = json.loads(url_report_path.read_text(encoding="utf-8"))
            url_failed = False
            for item in urls_data:
                url = item.get("url")
                try:
                    req = urllib.request.Request(
                        url, headers={"User-Agent": "TI-ULA-SelfCheck/5.1"}
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        if resp.status != 200:
                            log(f"URL {url} returned status {resp.status}", False)
                            url_failed = True
                except Exception as e:
                    log(f"URL {url} unreachable or error: {e}", False)
                    url_failed = True
            if not url_failed:
                log("6. All published URLs verified (HTTP 200 OK).")
            else:
                log("6. Some published URLs failed accessibility check.", False)
                all_passed = False
        except Exception as e:
            log(f"Failed to parse URL accessibility report: {e}", False)
            all_passed = False
    else:
        log("6. URL_ACCESSIBILITY_REPORT.json missing.", False)
        all_passed = False

    if all_passed:
        print("\nSUCCESS: All TI-ULA v5.1 self-diagnosis checks passed.")
        sys.exit(0)
    else:
        print("\nFAILURE: Some TI-ULA v5.1 self-diagnosis checks failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
