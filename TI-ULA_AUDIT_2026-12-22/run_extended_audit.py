import hashlib
import json
import re
from pathlib import Path

ROOT_GH = Path(r"H:\gh_pages_3_3192")
ROOT_ACTOR = Path(r"H:\ACTOR_DEV_ENV")
AUDIT_DIR = ROOT_GH / "TI-ULA_AUDIT_2026-12-22"


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def audit_duplicates():
    files = list(ROOT_GH.glob("*.pdf")) + list(ROOT_GH.glob("*.html"))
    hash_map = {}
    for f in files:
        if f.is_file():
            sha = compute_sha256(f)
            size = f.stat().st_size
            hash_map.setdefault(sha, []).append(
                {"name": f.name, "path": str(f.relative_to(ROOT_GH)), "size": size}
            )

    duplicates = {sha: items for sha, items in hash_map.items() if len(items) > 1}

    all_repo_files = (
        list(ROOT_GH.glob("**/*.html"))
        + list(ROOT_GH.glob("**/*.json"))
        + list(ROOT_GH.glob("**/*.md"))
    )

    report_groups = []

    for sha, items in duplicates.items():
        group_info = {
            "sha256": sha,
            "retention_policy": "KEEP_BOTH_EVIDENCE_ALIAS",
            "files": [],
        }
        for item in items:
            name = item["name"]
            refs = 0
            for rf in all_repo_files:
                try:
                    text = rf.read_text(encoding="utf-8", errors="ignore")
                    if name in text:
                        refs += text.count(name)
                except Exception:
                    pass
            group_info["files"].append(
                {"name": name, "size_bytes": item["size"], "repo_references": refs}
            )
        report_groups.append(group_info)

    out_json = AUDIT_DIR / "DUPLICATES_AUDIT.json"
    with open(out_json, "w", encoding="utf-8", newline="\n") as out:
        json.dump(
            {"policy": "KEEP_BOTH_EVIDENCE_ALIAS", "duplicate_groups": report_groups},
            out,
            indent=2,
            ensure_ascii=False,
        )
        out.write("\n")
    return report_groups


def scan_raw_hash_evidence():
    hash_regex = re.compile(r"^[0-9a-fA-F]{32,128}$")

    registry = []

    for base_repo in [ROOT_GH, ROOT_ACTOR]:
        for p in base_repo.glob("**/*"):
            if p.is_file() and not any(part.startswith(".") for part in p.parts):
                if hash_regex.match(p.name):
                    sha = compute_sha256(p)
                    size = p.stat().st_size
                    try:
                        with open(p, "rb") as bf:
                            sig = bf.read(8).hex()
                    except Exception:
                        sig = "unknown"

                    refs = []
                    for rf in base_repo.glob("**/*.{html,json,md,py,txt}"):
                        if not any(part.startswith(".") for part in rf.parts):
                            try:
                                text = rf.read_text(encoding="utf-8", errors="ignore")
                                if p.name in text:
                                    refs.append(str(rf.relative_to(base_repo)))
                            except Exception:
                                pass

                    registry.append(
                        {
                            "repo": base_repo.name,
                            "path": str(p.relative_to(base_repo)),
                            "sha256": sha,
                            "size_bytes": size,
                            "signature_hex": sig,
                            "referencing_files": refs,
                        }
                    )

    reg_path = AUDIT_DIR / "RAW_HASH_EVIDENCE_REGISTRY.json"
    with open(reg_path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(registry, out, indent=2, ensure_ascii=False)
        out.write("\n")
    return registry


if __name__ == "__main__":
    g = audit_duplicates()
    reg = scan_raw_hash_evidence()
    print(
        f"Audit completed. Duplicate groups: {len(g)}, Raw hash evidence items found: {len(reg)}"
    )
