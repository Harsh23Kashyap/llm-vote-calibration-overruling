"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(__file__))
from project_data import MEASUREMENTS, PKG, SUMMARY, project_measurement  # noqa: E402

DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    summary = json.load(open(os.path.join(PKG, SUMMARY)))
    problems = []
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data_sha256 does not match the published body")
    if [c["id"] for c in data["claims"]] != list(claims):
        problems.append("claim ids or their order differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
            continue
        for key in ("text", "label", "evidence", "display_values"):
            if src[key] != c[key]:
                problems.append(f"claim {c['id']} {key} differs from claims.json")
    expected = [project_measurement(m, summary, claims[m["claim"]]) for m in MEASUREMENTS]
    if data.get("measurements") != expected:
        problems.append("measurements differ from a fresh projection of results/extension-run/summary.json")
    scale = data.get("scale", {})
    if scale.get("margin") not in claims[scale.get("margin_claim", "C4")]["display_values"]:
        problems.append("chart margin is not a display value of its claim")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
