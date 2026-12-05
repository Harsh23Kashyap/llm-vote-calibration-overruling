"""Check a comparison downloaded from the bench against the published data.json.

Usage: python3 website/tools/check_export.py <export.json> [data.json]
Exit 0 only if the provenance, the claim ids and every measurement field match the published data.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]
FIELDS = ("id", "claim", "estimate", "name", "setting", "value", "lo", "hi", "n", "unit", "evidence")


def relation(a, b):
    if a["id"] == b["id"]:
        return "same measurement"
    return "same setting" if a["panel"] == b["panel"] else "different settings"


def check(export, data):
    problems = []
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data.get("data_sha256"):
        problems.append("published data.json does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256"):
        if export.get(key) != data.get(key):
            problems.append(f"{key} {export.get(key)!r} does not match the published {data.get(key)!r}")
    if not export.get("exported_at"):
        problems.append("exported_at is missing")
    measurements = {m["id"]: m for m in data["measurements"]}
    claims = {c["id"]: c for c in data["claims"]}
    comparison = export.get("comparison") or {}
    picked = []
    for side in ("first", "second"):
        rec = comparison.get(side) or {}
        m = measurements.get(rec.get("id"))
        if not m:
            problems.append(f"{side}: unknown measurement {rec.get('id')!r}")
            continue
        picked.append(m)
        for field in FIELDS:
            if rec.get(field) != m.get(field):
                problems.append(f"{side}.{field} {rec.get(field)!r} differs from the published {m.get(field)!r}")
        shown = claims[m["claim"]]["display_values"]
        for field in ("value", "lo", "hi", "n"):
            if m.get(field) is not None and m[field] not in shown:
                problems.append(f"{side}.{field} {m[field]} is not a display value of claim {m['claim']}")
    if len(picked) == 2:
        want_ids = list(dict.fromkeys(m["claim"] for m in picked))
        if export.get("claim_ids") != want_ids:
            problems.append(f"claim_ids {export.get('claim_ids')!r} should be {want_ids!r}")
        if comparison.get("relation") != relation(*picked):
            problems.append(f"relation {comparison.get('relation')!r} should be {relation(*picked)!r}")
    return problems


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    data_path = argv[2] if len(argv) > 2 else next((p for p in DEFAULT_DATA if os.path.exists(p)), None)
    if not data_path:
        print("FAIL no data.json found next to the site")
        return 1
    with open(argv[1]) as f:
        export = json.load(f)
    with open(data_path) as f:
        data = json.load(f)
    problems = check(export, data)
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"({os.path.basename(argv[1])} against {os.path.relpath(data_path, os.path.join(HERE, '..'))})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
