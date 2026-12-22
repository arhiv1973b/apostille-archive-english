import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_DIR = Path(__file__).resolve().parent


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def main():
    files = list(ROOT.glob("*.pdf")) + list(ROOT.glob("*.html"))

    hash_map = {}
    for f in files:
        if f.is_file():
            sha = compute_sha256(f)
            size = f.stat().st_size
            hash_map.setdefault(sha, []).append(
                {"name": f.name, "path": str(f.relative_to(ROOT)), "size": size}
            )

    duplicates = {sha: items for sha, items in hash_map.items() if len(items) > 1}

    all_repo_files = (
        list(ROOT.glob("**/*.html"))
        + list(ROOT.glob("**/*.json"))
        + list(ROOT.glob("**/*.md"))
    )
    ref_counts = {}
    for sha, items in duplicates.items():
        for item in items:
            name = item["name"]
            count = 0
            for rf in all_repo_files:
                try:
                    text = rf.read_text(encoding="utf-8", errors="ignore")
                    if name in text:
                        count += text.count(name)
                except Exception:
                    pass
            ref_counts[name] = count

    report_data = []
    total_wasted_bytes = 0

    print("=== PDF & HTML Duplicate Audit (Root) ===")
    for sha, items in duplicates.items():
        items_sorted = sorted(items, key=lambda x: len(x["name"]))
        primary = items_sorted[0]
        group_wasted = 0
        group_info = {"sha256": sha, "primary": primary["name"], "duplicates": []}

        for dup in items_sorted[1:]:
            wasted = dup["size"]
            total_wasted_bytes += wasted
            group_wasted += wasted
            refs = ref_counts.get(dup["name"], 0)
            group_info["duplicates"].append(
                {"name": dup["name"], "size": wasted, "repo_references": refs}
            )
        report_data.append(group_info)

    total_wasted_mb = total_wasted_bytes / (1024 * 1024)
    print(f"Total duplicate files: {sum(len(g['duplicates']) for g in report_data)}")
    print(f"Total space that can be freed: {total_wasted_mb:.2f} MB")

    out_json = AUDIT_DIR / "DUPLICATES_AUDIT.json"
    with open(out_json, "w", encoding="utf-8", newline="\n") as out:
        json.dump(
            {
                "total_wasted_bytes": total_wasted_bytes,
                "total_wasted_mb": round(total_wasted_mb, 2),
                "duplicate_groups": report_data,
                "reference_counts": ref_counts,
            },
            out,
            indent=2,
            ensure_ascii=False,
        )
        out.write("\n")
    print(f"Audit saved to {out_json}")


if __name__ == "__main__":
    main()
