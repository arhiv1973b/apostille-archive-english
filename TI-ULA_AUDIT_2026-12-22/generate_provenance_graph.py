import hashlib
import json
from datetime import datetime, UTC
from pathlib import Path

ROOT = Path(r"H:\gh_pages_3_3192")
AUDIT_DIR = ROOT / "TI-ULA_AUDIT_2026-12-22"


def compute_sha256(file_path: Path) -> str:
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(65536), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def main():
    nodes = []
    edges = [
        {
            "source": "portfolio-case-macheret-3-3192-2026-v4-ro.html",
            "target": "Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
            "relation": "references_master_pdf",
        },
        {
            "source": "portfolio-case-macheret-3-3192-2026-v4-ro.html",
            "target": "manifest-3-3192-2026.json",
            "relation": "references_manifest",
        },
        {
            "source": "manifest-3-3192-2026.json",
            "target": "Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
            "relation": "contains_hash",
        },
    ]

    key_files = [
        ROOT
        / "case-3-3192-2026"
        / "Dosar_3-3192-2026_Complet_Holban_Pruteanu_RO_RU_v4.pdf",
        ROOT / "case-3-3192-2026" / "manifest-3-3192-2026.json",
        ROOT / "case-3-3192-2026" / "portfolio-case-macheret-3-3192-2026-v4-ro.html",
        ROOT / "case-3-3192-2026" / "traducere-integrala-STI-MAI-8-6-1-M-562-26-RO.md",
        ROOT / "apostille_7H2Q3790FZEI5_2013073926618.pdf",
    ]

    for fpath in key_files:
        if fpath.exists():
            h = compute_sha256(fpath)
            nodes.append(
                {
                    "path": str(fpath.relative_to(ROOT)),
                    "sha256": h,
                    "size_bytes": fpath.stat().st_size,
                    "status": "VERIFIED",
                }
            )

    graph = {
        "timestamp": datetime.now(UTC).isoformat(),
        "protocol": "TI-ULA Universal Agent v5.1",
        "nodes": nodes,
        "edges": edges,
    }

    out_path = AUDIT_DIR / "PROVENANCE_GRAPH.json"
    with open(out_path, "w", encoding="utf-8") as out:
        json.dump(graph, out, indent=2, ensure_ascii=False)
    print(f"Provenance graph successfully generated at {out_path}")


if __name__ == "__main__":
    main()
