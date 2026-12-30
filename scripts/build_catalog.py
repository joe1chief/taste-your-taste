#!/usr/bin/env python3
"""Build the public gallery and README activity feed from Radar's local records."""

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote

if __package__:
    from .almanac_assets import refresh_readme_cover, render_assets
    from .llm_client import BLOCKING_HTTP_STATUSES, SAFE_BLOCKING_ERROR_CODES
else:
    from almanac_assets import refresh_readme_cover, render_assets
    from llm_client import BLOCKING_HTTP_STATUSES, SAFE_BLOCKING_ERROR_CODES


REPOSITORY = "joe1chief/taste-your-taste"
GITHUB = f"https://github.com/{REPOSITORY}"
RAW_GITHUB = f"https://raw.githubusercontent.com/{REPOSITORY}/main"
START = "<!-- TASTE:LATEST:START -->"
END = "<!-- TASTE:LATEST:END -->"
IDENTITY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")


def timestamp(value):
    if not value:
        return None
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp requires a timezone: {value}")
    return parsed.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def repository_name(value):
    if not IDENTITY.fullmatch(value) or any(part in {".", ".."} for part in value.split("/")):
        raise ValueError(f"Invalid repository identity: {value}")
    return value


def local_directory(root, relative):
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Invalid archive path: {relative}")
    target = root / path
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Archive escapes repository: {relative}")
    return target if target.is_dir() else None


def archive_url(directory, root):
    return f"{GITHUB}/tree/main/{quote(directory.relative_to(root).as_posix(), safe='/')}" if directory else None


def raw_file_entries(directory, root):
    """Collect relative raw URLs for non-metadata rule files in an archive or curated folder."""
    if not directory or not directory.is_dir():
        return []
    entries = []
    for item in sorted(directory.rglob("*")):
        if not item.is_file() or item.is_symlink():
            continue
        rel_inside = item.relative_to(directory).as_posix()
        if rel_inside.upper() in {"META.JSON", "README.MD"}:
            continue
        rel_repo = item.relative_to(root).as_posix()
        entries.append({
            "name": rel_inside,
            "path": rel_repo,
            "raw_url": f"{RAW_GITHUB}/{quote(rel_repo, safe='/')}",
        })
    return entries


def load_skills_catalog(root):
    """Build catalog metadata for modular skills under skills/*/SKILL.md when present."""
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    skills = []
    for child in sorted(skills_dir.iterdir()):
        if not child.is_dir() or child.is_symlink():
            continue
        skill_file = child / "SKILL.md"
        if not skill_file.is_file():
            continue
        text = skill_file.read_text(encoding="utf-8", errors="replace")
        name = child.name
        description = "Modular agent skill playbook."
        fm_match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
        if fm_match:
            fm = fm_match.group(1)
            m_name = re.search(r"^name:\s*(.+)$", fm, re.MULTILINE)
            m_desc = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
            if m_name:
                name = m_name.group(1).strip().strip("\"'")
            if m_desc:
                description = m_desc.group(1).strip().strip("\"'")
        rel_repo = skill_file.relative_to(root).as_posix()
        skills.append({
            "id": child.name,
            "name": name,
            "description": description[:240],
            "path": rel_repo,
            "url": f"{GITHUB}/blob/main/{quote(rel_repo, safe='/')}",
            "raw_url": f"{RAW_GITHUB}/{quote(rel_repo, safe='/')}",
        })
    return skills


def issue_url(value):
    if value and re.fullmatch(re.escape(GITHUB) + r"/issues/[0-9]+", value):
        return value
    return None


def build_catalog(root, scan=None):
    raw = (root / "data/seen_repos.json").read_bytes()
    database = json.loads(raw)
    projects = []
    identities = set()
    for name, row in database.items():
        repository_name(name)
        if name.lower() in identities:
            raise ValueError(f"Duplicate repository identity: {name}")
        identities.add(name.lower())
        status = row["status"]
        if status == "pending_review":  # Legacy Radar records are already public; no approval gate.
            status = "discovered"
        if status not in {"curated", "discovered"}:
            raise ValueError(f"Unsupported review status for {name}: {status}")
        curated = local_directory(root, row["dir"]) if row.get("dir") else None
        discovered = local_directory(root, f"discovered/{name.lower()}")
        meta = {}
        if discovered:
            meta = json.loads((discovered / "META.json").read_text(encoding="utf-8"))
            if not isinstance(meta, dict) or meta.get("repo", "").lower() != name.lower():
                raise ValueError(f"Archive ownership mismatch: {name}")
        discovered_at = timestamp(row.get("discovered_at"))
        history = sorted(row.get("evolution_history", []), key=lambda e: timestamp(e["timestamp"]))
        evolution_at = timestamp(history[-1]["timestamp"]) if history else None
        updated_at = max(filter(None, [discovered_at, evolution_at]), default=None)
        evolved = bool(evolution_at and evolution_at == updated_at)
        files = row.get("files", [])
        highlights = meta.get("highlights") or []
        primary_dir = curated if (status == "curated" and curated) else (discovered or curated)
        projects.append({
            "repo": name,
            "status": status,
            "stars": row.get("stars", 0),
            "language": row.get("language") or "General",
            "archetype": row.get("archetype") or "Unclassified",
            "vibe": row.get("vibe") or row.get("description") or "Archived agent instructions.",
            "file": ", ".join(files) or "Agent skills",
            "highlight": highlights[0] if highlights else "Explore the archived source instructions.",
            "highlights": highlights[:3],
            "evolution_count": len(history),
            "raw_files": raw_file_entries(primary_dir, root),
            "source_url": f"https://github.com/{name}",
            "archive_url": archive_url(discovered or curated, root),
            "curated_url": archive_url(curated, root),
            "issue_url": issue_url(row.get("issue_url")),
            "discovered_at": discovered_at,
            "updated_at": updated_at,
            "latest_change": "Rules updated" if evolved else "New discovery" if discovered_at else "Curated project",
        })
        provenance = history[-1] if evolved else row
        if type(provenance.get("llm_powered")) is bool:
            projects[-1]["llm_powered"] = provenance["llm_powered"]
            reason = provenance.get("analysis_reason")
            change = provenance.get("change")
            if (evolved and not provenance["llm_powered"] and change in ("added", "deleted")
                    and reason == f"file_{change}"):
                projects[-1]["analysis_reason"] = reason
                projects[-1]["latest_change"] = f"File {change}"
            else:
                projects[-1]["analysis_reason"] = reason if safe_analysis_reason(reason) else "unknown"
    projects.sort(key=lambda p: p["repo"].lower())
    projects.sort(key=lambda p: p["updated_at"] or "", reverse=True)
    counts = {"total": len(projects)}
    counts.update({status: sum(p["status"] == status for p in projects) for status in ("curated", "discovered")})
    catalog = {
        "schema_version": 2,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "last_scan": scan,
        "latest_update": max((p["updated_at"] for p in projects if p["updated_at"]), default=None),
        "counts": counts,
        "projects": projects,
    }
    skills = load_skills_catalog(root)
    if skills:
        catalog["skills"] = skills
    return catalog


def render_readme(catalog):
    lines = ["## Latest Radar Activity", ""]
    scan = catalog["last_scan"]
    scanned_at = timestamp(scan["completed_at"]) if scan else None
    latest_at = catalog["latest_update"]
    receipts = []
    if scanned_at:
        receipts.append(f"Last completed scan: [`{scanned_at}`]({scan['run_url']})")
    if latest_at and latest_at != scanned_at:
        receipts.append(f"Last archive change: `{latest_at}`")
    if receipts:
        lines.extend([" · ".join(receipts), ""])

    latest = [p for p in catalog["projects"] if p["updated_at"]][:5]
    if not latest:
        lines.append("No discoveries or rule changes recorded yet.")
        return "\n".join(lines)

    previous_day = None
    for project in latest:
        rules = f"[Archive]({project['archive_url']})" if project["archive_url"] else f"[Source]({project['source_url']})"
        day = project["updated_at"][:10]
        if day != previous_day:
            if previous_day is not None:
                lines.append("")
            lines.extend([f"`{day}` UTC", ""])
            previous_day = day
        change = project["latest_change"]
        if change == "New discovery" and project["status"] != "curated":
            change = "Radar discovery"
        lines.append(f"- `{project['repo']}` · {change} · {rules}")
    return "\n".join(lines)


def update_readme(original, catalog):
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("README must contain exactly one Latest Radar Activity marker pair")
    before, tail = original.split(START)
    _, after = tail.split(END)
    return before + START + "\n" + render_readme(catalog) + "\n" + END + after


def safe_analysis_reason(reason):
    ordinary = {"model", "not_configured", "provider_blocked", "trivial",
                "identical_prompt_slices", "request_error", "output_truncated"}
    return isinstance(reason, str) and (reason in ordinary or bool(re.fullmatch(r"http_[1-5][0-9]{2}", reason)))


def validate_analysis_receipt(receipt):
    """Reject malformed counts or non-allowlisted fields before public publication."""
    fields = {
        "state", "configured", "analyses", "model_completed", "deterministic",
        "provider_requests", "provider_failures", "blocked_http_status", "blocked_error_code", "reasons",
    }
    if not isinstance(receipt, dict) or receipt.keys() != fields:
        raise ValueError("Invalid model analysis receipt fields")
    integer_fields = fields - {"state", "configured", "blocked_http_status", "blocked_error_code", "reasons"}
    if type(receipt["configured"]) is not bool or any(
        type(receipt[key]) is not int or receipt[key] < 0 for key in integer_fields
    ):
        raise ValueError("Invalid model analysis receipt counts")
    reasons = receipt["reasons"]
    if not isinstance(reasons, dict) or any(
        not safe_analysis_reason(key) or type(value) is not int or value <= 0
        for key, value in reasons.items()
    ):
        raise ValueError("Invalid model analysis receipt reasons")
    failure_count = sum(value for key, value in reasons.items()
                        if key.startswith("http_") or key in {"request_error", "output_truncated"})
    model_count = reasons.get("model", 0)
    blocked = receipt["blocked_http_status"]
    error_code = receipt["blocked_error_code"]
    state = ("degraded" if failure_count else "not_configured" if not receipt["configured"]
             else "healthy" if model_count else "not_exercised")
    if (
        receipt["state"] != state
        or receipt["analyses"] != sum(reasons.values())
        or receipt["model_completed"] != model_count
        or receipt["deterministic"] != receipt["analyses"] - model_count
        or receipt["provider_failures"] != failure_count
        or receipt["provider_requests"] != model_count + failure_count
        or (not receipt["configured"] and receipt["provider_requests"])
        or (blocked is not None and (type(blocked) is not int or blocked not in BLOCKING_HTTP_STATUSES
                                    or not reasons.get(f"http_{blocked}")))
        or (reasons.get("provider_blocked") and blocked is None)
        or (error_code is not None and (blocked is None or not isinstance(error_code, str)
                                        or error_code not in SAFE_BLOCKING_ERROR_CODES))
    ):
        raise ValueError("Inconsistent model analysis receipt")


def generate(root, check=False, record_scan=False, run_url=None, analysis_receipt=None):
    state_path = root / "data/radar_status.json"
    scan = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else None
    if analysis_receipt is not None and not record_scan:
        raise ValueError("Model analysis receipt requires --record-scan")
    if record_scan:
        if check or not run_url:
            raise ValueError("--record-scan requires --run-url and cannot be combined with --check")
        scan = {"completed_at": timestamp(dt.datetime.now(dt.timezone.utc).isoformat()), "run_url": run_url}
        if analysis_receipt is not None:
            scan["analysis"] = analysis_receipt
    if scan:
        if "analysis" in scan:
            validate_analysis_receipt(scan["analysis"])
        timestamp(scan["completed_at"])
        if not re.fullmatch(re.escape(GITHUB) + r"/actions/runs/[0-9]+", scan["run_url"]):
            raise ValueError("Scan evidence must link to a workflow run in this repository")
    catalog = build_catalog(root, scan)
    assets = render_assets(root, catalog)
    readme_path = root / "README.md"
    readme = update_readme(readme_path.read_text(encoding="utf-8"), catalog)
    outputs = {
        root / "docs/catalog.json": json.dumps(catalog, indent=2, ensure_ascii=True) + "\n",
        readme_path: refresh_readme_cover(readme, catalog, assets, root),
        **assets,
    }
    if record_scan:
        outputs[state_path] = json.dumps(scan, indent=2) + "\n"
    stale = [path for path, content in outputs.items() if not path.exists() or path.read_text(encoding="utf-8") != content]
    if check and stale:
        raise ValueError("Generated catalog is stale: " + ", ".join(str(p.relative_to(root)) for p in stale))
    if not check:
        for path in stale:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(outputs[path], encoding="utf-8")
    return catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--check", action="store_true", help="Fail if generated files are stale; write nothing")
    parser.add_argument("--record-scan", action="store_true", help="Record a just-completed Radar scan")
    parser.add_argument("--run-url", help="GitHub Actions run that completed the scan")
    parser.add_argument("--analysis-receipt", type=Path, help="Safe analysis receipt from the scan")
    args = parser.parse_args()
    try:
        receipt = json.loads(args.analysis_receipt.read_text(encoding="utf-8")) if args.analysis_receipt else None
        catalog = generate(args.root.resolve(), args.check, args.record_scan, args.run_url, receipt)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"Catalog build failed: {exc}\n")
    counts = catalog["counts"]
    print(f"Catalog verified: {counts['total']} projects, {counts['curated']} curated, {counts['discovered']} automatically indexed.")


if __name__ == "__main__":
    main()
