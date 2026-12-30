#!/usr/bin/env python3
"""
Taste Radar - Autonomous LLM-powered discovery & archiving of developer taste files
(CLAUDE.md, .agent, .cursorrules, AGENTS.md, copilot-instructions.md, SKILL.md)
across GitHub Trending and high-star repos.

Part of: taste-your-taste (https://github.com/joe1chief/taste-your-taste)
"""

import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Set

# Try importing LLMTasteClient from local directory
try:
    from llm_client import LLMTasteClient
except ImportError:
    from scripts.llm_client import LLMTasteClient

# Candidate root files and directories to inspect
INTERESTING_ROOT_FILES = {
    "claude.md",
    ".cursorrules",
    "agents.md",
    ".windsurfrules",
    ".clinerules",
    "gemini.md",
    "skill.md",
}

INTERESTING_DIRS = {
    ".claude",
    ".agent",
    ".agents",
    ".cursor",
    ".windsurf",
    ".cline",
    ".github",
    ".skills",
    "skills",
}

MAX_TREE_REQUESTS = 64
MAX_BLOBS = 256
MAX_BLOB_BYTES = 1024 * 1024
MAX_RETRIES_PER_SCAN = 12
IGNORE_DIRS = {".git", "node_modules", ".venv", "__pycache__"}
CONTEXT_DIRS = {"example", "examples", "fixtures", "__fixtures__", "vendor", "third_party", "mirror", "mirrors"}


def is_rule(path: str) -> bool:
    *dirs, name = path.lower().split("/")
    if IGNORE_DIRS.intersection(dirs):
        return False
    if name in INTERESTING_ROOT_FILES or path.lower() == ".github/copilot-instructions.md":
        return True
    return bool(INTERESTING_DIRS.intersection(dirs)) and (
        name in {"skills.md", "rules.md"} or name.endswith(".mdc")
        or (len(dirs) == 1 and ("cursor" in name or name.startswith(("claude.", "agents.", "skill."))))
        or (".github" in dirs and name.endswith(".instructions.md"))
    )


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def git_id(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
        raise ValueError("Missing or invalid Git object ID")
    return value


def failed_analysis(record: Dict[str, Any]) -> bool:
    reason = record.get("analysis_reason")
    return record.get("llm_powered") is False and isinstance(reason, str) and (
        reason in {"request_error", "output_truncated", "provider_blocked"}
        or re.fullmatch(r"http_[45][0-9]{2}", reason) is not None
    )


# GitHub Code Search Queries to poll
SEARCH_QUERIES = [
    "filename:CLAUDE.md",
    "filename:AGENTS.md",
    "filename:SKILL.md",
    "path:.claude/ filename:CLAUDE.md",
    "path:.github/ filename:copilot-instructions.md",
    "path:.agent/ rules",
    "filename:.cursorrules",
]


class GitHubAPI:
    """Lightweight wrapper for GitHub REST API using urllib (zero external dependencies)."""

    def __init__(self, token: Optional[str] = None):
        self.token = token or self._detect_token()
        self.headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "Taste-Your-Taste-Radar/2.0",
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

    @staticmethod
    def _detect_token() -> Optional[str]:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            return token.strip()
        try:
            res = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
        return None

    def request(
        self,
        endpoint_or_url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        method: Optional[str] = None,
        raw_response: bool = False,
        allow_404: bool = False,
    ) -> Any:
        if endpoint_or_url.startswith("http://") or endpoint_or_url.startswith("https://"):
            url = endpoint_or_url
        else:
            url = f"https://api.github.com{endpoint_or_url}"

        if params:
            query_string = urllib.parse.urlencode(params)
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}{query_string}"

        encoded_data = None
        headers = dict(self.headers)
        if raw_response:
            headers["Accept"] = "application/vnd.github.raw"

        if data is not None:
            encoded_data = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"
            if not method:
                method = "POST"

        req = urllib.request.Request(url, data=encoded_data, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                if raw_response:
                    payload = resp.read(MAX_BLOB_BYTES + 1)
                    if len(payload) > MAX_BLOB_BYTES:
                        raise ValueError("Rule exceeds the download limit")
                    return payload.decode("utf-8")
                content = resp.read().decode("utf-8")
                return json.loads(content) if content else {}
        except urllib.error.HTTPError as e:
            if e.code == 404 and allow_404:
                return None
            err_body = e.read().decode("utf-8", errors="replace")
            print(f"[API Error] HTTP {e.code} for {url}: {err_body[:180]}", file=sys.stderr)
            raise e

    def get_repo(self, full_name: str) -> Optional[Dict[str, Any]]:
        try:
            return self.request(f"/repos/{full_name}", allow_404=True)
        except Exception:
            return None

    def get_file_content(self, full_name: str, path: str, sha: str) -> str:
        content = self.request(f"/repos/{full_name}/git/blobs/{git_id(sha)}", raw_response=True)
        if not isinstance(content, str) or "\0" in content or blob_sha(content.encode("utf-8")) != sha:
            raise ValueError(f"Invalid blob for {path}")
        return content

    def rule_tree(self, full_name: str, root_sha: str) -> Dict[str, str]:
        files: Dict[str, str] = {}
        pending = [("", root_sha, True)]
        for _ in range(MAX_TREE_REQUESTS):
            prefix, sha, recursive = pending.pop()
            result = self.request(f"/repos/{full_name}/git/trees/{sha}", params={"recursive": 1} if recursive else None)
            if result["sha"] != sha or not isinstance(result["tree"], list):
                raise ValueError(f"Invalid tree at {prefix or '/'}")
            if result["truncated"] is True and recursive:
                pending.append((prefix, sha, False))
                continue
            if result["truncated"] is not False:
                raise ValueError(f"Incomplete listing at {prefix or '/'}")
            for item in result["tree"]:
                path = prefix + item["path"]
                kind = item["type"]
                if kind == "tree":
                    if not recursive and item["path"].lower() not in IGNORE_DIRS:
                        pending.append((path + "/", git_id(item["sha"]), True))
                elif kind == "blob" and item["mode"] not in {"100644", "100755", "120000"}:
                    raise ValueError(f"Unexpected blob mode at {path}")
                elif kind == "blob" and item["mode"] != "120000" and is_rule(path):
                    if item.get("size", 0) > MAX_BLOB_BYTES:
                        raise ValueError(f"Rule exceeds the download limit: {path}")
                    files[path] = git_id(item["sha"])
                elif kind not in {"commit", "blob"}:
                    raise ValueError(f"Unexpected Git entry at {path}")
            if not pending:
                return dict(sorted(files.items(), key=lambda pair: (pair[0].count("/"), pair[0])))
        raise ValueError("Tree traversal budget exhausted")

    def search_code(self, query: str, per_page: int = 10) -> List[Dict[str, Any]]:
        try:
            data = self.request("/search/code", params={"q": query, "per_page": per_page})
            return data.get("items", [])
        except Exception as e:
            print(f"[Search Notice] Query '{query}': {e}", file=sys.stderr)
            return []

def fetch_trending_repos(since: str = "daily") -> List[str]:
    """Scrape GitHub trending page for trending repositories."""
    url = f"https://github.com/trending?since={since}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
    repos: List[str] = []
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8")
            matches = re.findall(r'href="/([a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)"[^>]*class="Link"', html)
            if not matches:
                matches = re.findall(
                    r'<h2 class="h3 lh-condensed">\s*<a href="/([a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)"',
                    html,
                )
            for m in matches:
                if "/" in m and not m.startswith("trending/") and not m.startswith("features/"):
                    if m not in repos:
                        repos.append(m)
    except Exception as e:
        print(f"[Warning] Failed to fetch trending ({since}): {e}", file=sys.stderr)
    return repos


def extract_highlights(content: str, max_lines: int = 15) -> str:
    """Extract snippet highlights or first non-empty lines."""
    lines = [line for line in content.splitlines() if line.strip()]
    snippet = "\n".join(lines[:max_lines])
    if len(lines) > max_lines:
        snippet += f"\n\n... ({len(lines) - max_lines} more lines)"
    return snippet


def resolve_archive_dir(full_name: str) -> Path:
    """Resolve an isolated archive, refusing unverified existing directories."""
    parts = full_name.split("/")
    if len(parts) != 2 or any(
        not re.fullmatch(r"[A-Za-z0-9_.-]+", part) or part in {".", ".."}
        for part in parts
    ):
        raise ValueError(f"Invalid repository identity: {full_name!r}")
    target = Path("discovered") / parts[0].lower() / parts[1].lower()
    for path in [*reversed(target.parents), target]:
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Unsafe archive directory: {path}")
    if target.exists() and any(target.iterdir()):
        read_archive_metadata(target, full_name)
    return target


def read_archive_metadata(directory: Path, full_name: str) -> Dict[str, Any]:
    """Require META.json to identify the repository before reading or writing."""
    meta_path = directory / "META.json"
    if meta_path.is_symlink():
        raise ValueError(f"Unsafe archive metadata: {meta_path}")
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Unverified archive directory: {directory}") from exc
    if not isinstance(meta, dict) or str(meta.get("repo", "")).lower() != full_name.lower():
        raise ValueError(f"Archive repository mismatch: {directory} ({full_name})")
    return meta


def archive_file(directory: Path, fpath: str) -> Path:
    """Preserve upstream relative paths without allowing archive escapes."""
    parts = fpath.split("/")
    if not fpath or any(part.lower() in {"", ".", "..", ".git"} for part in parts) or "\\" in fpath:
        raise ValueError(f"Unsafe archive file: {fpath!r}")
    if parts[0].lower() == "meta.json":
        raise ValueError("META.json is reserved for archive identity")
    dest = directory.joinpath(*parts)
    for path in [dest, *dest.parents]:
        if path == directory.parent:
            break
        if path.is_symlink():
            raise ValueError(f"Unsafe archive file: {path}")
    return dest


@contextmanager
def archive_update(
    full_name: str, files: Dict[str, str], meta: Dict[str, Any], removed: Optional[Set[str]] = None
) -> Iterator[Path]:
    """Shared write boundary for intake, evolution, and PR staging."""
    directory = resolve_archive_dir(full_name)
    removed = removed or set()
    for path in set(files) | removed:
        archive_file(directory, path)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
        staged = Path(temp) / "new"
        backup = Path(temp) / "old"
        if directory.exists():
            shutil.copytree(directory, staged, symlinks=True)
        else:
            staged.mkdir()
        for path in removed:
            archive_file(staged, path).unlink(missing_ok=True)
        for path, content in files.items():
            dest = archive_file(staged, path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content.encode("utf-8"))
        (staged / "META.json").write_text(
            json.dumps({**meta, "repo": full_name}, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        if directory.exists():
            directory.rename(backup)
        try:
            staged.rename(directory)
            yield directory
        except BaseException:
            if directory.exists() and not staged.exists():
                directory.rename(staged)
            if backup.exists():
                backup.rename(directory)
            raise


def write_archive(full_name: str, files: Dict[str, str], meta: Dict[str, Any]) -> Path:
    with archive_update(full_name, files, meta) as directory:
        return directory


class TasteRadar:
    def __init__(
        self,
        api: GitHubAPI,
        target_repo: Optional[str] = None,
        db_path: str = "data/seen_repos.json",
        min_stars: int = 1000,
        dry_run: bool = False,
        save_tastes: bool = True,
        create_pr: bool = False,
    ):
        self.api = api
        self.target_repo = target_repo
        self.db_path = Path(db_path)
        self.min_stars = min_stars
        self.dry_run = dry_run
        self.save_tastes = save_tastes
        self.create_pr = create_pr
        self.db: Dict[str, Any] = self._load_db()
        self.llm = LLMTasteClient(model=os.environ.get("RADAR_MODEL"))
        self.source_commits: Dict[str, str] = {}
        self.visited: Optional[Set[str]] = None
        self.failed: Set[str] = set()
        self.retry_stats: Dict[str, int] = {}

    def _load_db(self) -> Dict[str, Any]:
        if not self.db_path.exists():
            return {}
        data = json.loads(self.db_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid repository database")
        return data

    def _save_db(self, data: Optional[Dict[str, Any]] = None) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.db_path.parent) as temp:
            staged = Path(temp) / "seen.json"
            staged.write_text(json.dumps(self.db if data is None else data, indent=2, ensure_ascii=False), encoding="utf-8")
            staged.replace(self.db_path)

    def _store_snapshot(
        self, full_name: str, row: Dict[str, Any], files: Dict[str, str],
        meta: Dict[str, Any], removed: Optional[Set[str]] = None,
    ) -> None:
        if row.get("status") != "curated" or not row.get("dir"):
            row["files"] = meta["files"]
        row["file_shas"] = meta["file_shas"]
        if "source_commit" in meta:
            row["source_commit"] = meta["source_commit"]
        with archive_update(full_name, files, meta, removed) if self.save_tastes else nullcontext():
            self._save_db({**self.db, full_name: row})
            self.db[full_name] = row

    def _defer(self, full_name: str, reason: str) -> None:
        self.failed.add(full_name)
        print(f"[Radar] Deferred {full_name}: {reason}. Retry with --refresh {full_name}", file=sys.stderr)

    def inspect_repo_taste_files(self, full_name: str) -> Optional[Dict[str, str]]:
        """Efficiently check if a repository has taste files with minimal API roundtrips.
        Returns mapping of {file_path: git_blob_sha}.
        """
        directory = resolve_archive_dir(full_name)
        try:
            head = self.api.request(f"/repos/{full_name}/commits/HEAD")
            commit = git_id(head["sha"])
            files = self.api.rule_tree(full_name, git_id(head["commit"]["tree"]["sha"]))
            if len({path.casefold() for path in files}) != len(files):
                raise ValueError("Case-colliding file paths")
            for path in files:
                archive_file(directory, path)
        except (OSError, KeyError, ValueError, TypeError, http.client.HTTPException) as exc:
            self._defer(full_name, f"tree unavailable ({exc})")
            return None
        self.source_commits[full_name] = commit
        return files

    def _download(self, full_name: str, shas: Dict[str, str]) -> Optional[Dict[str, str]]:
        contents: Dict[str, str] = {}
        blobs: Dict[str, str] = {}
        if len(set(shas.values())) > MAX_BLOBS:
            self._defer(full_name, "blob budget exceeded")
            return None
        for path, sha in shas.items():
            if sha not in blobs:
                try:
                    content = self.api.get_file_content(full_name, path, sha)
                    if content is None:
                        raise ValueError("missing blob")
                except (OSError, ValueError, http.client.HTTPException) as exc:
                    self._defer(full_name, f"{path} at {sha} ({exc})")
                    return None
                blobs[sha] = content
            contents[path] = blobs[sha]
        return contents

    def _snapshot(self, full_name: str, shas: Dict[str, str], contents: Dict[str, str]) -> Dict[str, Any]:
        snapshot: Dict[str, Any] = {"files": list(shas), "file_shas": shas}
        if full_name in self.source_commits:
            snapshot["source_commit"] = self.source_commits[full_name]
        references = {}
        for path, content in contents.items():
            ref = re.fullmatch(r"@?((?:\./)?(?:AGENTS|CLAUDE|GEMINI|SKILL)\.md)", content.strip(), re.I)
            if ref:
                target = (Path(path).parent / ref.group(1)).as_posix()
                if target != path and target in shas:
                    references[path] = target
        snapshot["references"] = references
        snapshot["context_paths"] = [p for p in shas if CONTEXT_DIRS.intersection(p.lower().split("/")[:-1])]
        return snapshot

    def check_and_handle_evolution(self, full_name: str, current_files: Dict[str, str]) -> bool:
        """Check if known repository has updated its taste instructions (Git Blob SHA mismatch)."""
        existing = self.db.get(full_name)
        if not existing:
            return False
        old_shas = existing.get("file_shas", {})
        archive_dir = resolve_archive_dir(full_name)
        archive_meta: Dict[str, Any] = {}
        previous_dir = archive_dir
        if (archive_dir / "META.json").exists():
            archive_meta = read_archive_metadata(archive_dir, full_name)
        elif not archive_dir.exists():
            # Historical top-level archives are read only with verified ownership.
            legacy_dir = Path(full_name.split("/")[-1])
            if legacy_dir.is_dir() and not legacy_dir.is_symlink() and (legacy_dir / "META.json").exists():
                try:
                    archive_meta = read_archive_metadata(legacy_dir, full_name)
                    previous_dir = legacy_dir
                except ValueError:
                    pass
            elif existing.get("dir"):
                curated = Path(existing["dir"])
                if not curated.is_absolute() and ".." not in curated.parts and curated.is_dir() and not curated.is_symlink():
                    previous_dir = curated

        pending: Dict[str, str] = {}
        contents: Dict[str, str] = {}
        for path, sha in current_files.items():
            local = archive_file(archive_dir, path)
            if self.save_tastes and local.is_file():
                data = local.read_bytes()
                if blob_sha(data) == sha and old_shas.get(path) == sha:
                    contents[path] = data.decode("utf-8")
                    continue
            elif not self.save_tastes and old_shas.get(path) == sha:
                continue
            pending[path] = sha

        tracked = set(archive_meta.get("files", [])) | set(archive_meta.get("file_shas", {})) | set(old_shas)
        removed = {path for path in tracked - current_files.keys() if is_rule(path)}
        curated = existing.get("status") == "curated" and bool(existing.get("dir"))
        indexed = old_shas == current_files and (curated or existing.get("files") == list(current_files))
        if full_name in self.source_commits and not existing.get("source_commit"):
            indexed = False
        archived = (
            not removed and archive_meta.get("file_shas") == current_files
            and archive_meta.get("files") == list(current_files)
        )
        if not pending and indexed and (not self.save_tastes or archived):
            return False
        downloaded = self._download(full_name, pending)
        if downloaded is None:
            return False
        contents.update(downloaded)
        snapshot = self._snapshot(full_name, current_files, contents)
        events = []
        if "file_shas" in existing and (old_shas or existing.get("source_commit")):
            for path in sorted(old_shas.keys() | current_files.keys()):
                old_sha, new_sha = old_shas.get(path), current_files.get(path)
                if old_sha == new_sha:
                    continue
                change = "added" if not old_sha else "deleted" if not new_sha else "modified"
                analysis: Dict[str, Any] = {}
                if change == "modified":
                    old_file = archive_file(previous_dir, path if previous_dir == archive_dir else Path(path).name)
                    old_content = old_file.read_text(encoding="utf-8") if old_file.is_file() else ""
                    analysis = self.llm.analyze_evolution(full_name, path, old_content, contents[path])
                    if analysis.get("trivial"):
                        continue
                events.append({
                    "file": path, "change": change, "old_sha": old_sha, "new_sha": new_sha,
                    "vibe_shift": analysis.get("vibe_shift", "Rule file " + change),
                    "summary": analysis.get("evolution_summary", f"{path} {change}."),
                    "key_changes": analysis.get("key_changes", []),
                    "llm_powered": bool(analysis.get("llm_powered")),
                    "analysis_reason": analysis.get("analysis_reason", "file_" + change),
                    "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                })

        print(f"[Radar] {full_name}: {len(pending)} refreshed, {len(removed)} removed, {len(events)} events")
        if self.dry_run:
            return True
        updated = dict(existing)
        if events:
            updated["evolution_history"] = existing.get("evolution_history", []) + events
        self._store_snapshot(full_name, updated, downloaded, {**archive_meta, **snapshot}, removed)
        return True

    def _inspect(self, full_name: str, source: str, candidates: List[Dict[str, Any]]) -> None:
        identity = full_name.lower()
        if self.visited is not None:
            if identity in self.visited:
                return
            self.visited.add(identity)
        name = next((k for k in self.db if k.lower() == identity), full_name)
        files = self.inspect_repo_taste_files(name)
        if files is None:
            return
        if name in self.db:
            self.check_and_handle_evolution(name, files)
        elif files:
            candidates.append({"repo": name, "files": list(files), "file_shas": files, "source": source})

    def scan_trending(self) -> List[Dict[str, Any]]:
        """Scan daily GitHub trending repositories for taste configs."""
        print("[Radar] 📡 Scanning GitHub Trending repositories...")
        trending_repos = fetch_trending_repos("daily")
        print(f"[Radar] Fetched {len(trending_repos)} trending repositories. Checking for taste files...")
        candidates: List[Dict[str, Any]] = []

        for full_name in trending_repos:
            self._inspect(full_name, "trending", candidates)
        return candidates

    def scan_popular_repos(self, max_check: int = 20) -> List[Dict[str, Any]]:
        """Scan recently active high-star repositories for taste configurations."""
        print(f"[Radar] ⭐ Scanning recently active high-star repositories (stars >= {self.min_stars})...")
        candidates: List[Dict[str, Any]] = []

        pushed_since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=14)).strftime("%Y-%m-%d")
        query = f"stars:>={self.min_stars} pushed:>={pushed_since}"

        try:
            data = self.api.request(
                "/search/repositories",
                params={"q": query, "sort": "updated", "order": "desc", "per_page": max_check},
            )
            items = data.get("items", [])
        except (OSError, ValueError) as e:
            print(f"[Radar] Failed scanning popular repos: {e}", file=sys.stderr)
            return []
        for repo in items:
            if repo.get("full_name"):
                self._inspect(repo["full_name"], "popular_stars", candidates)
        return candidates

    def scan_code_search(self, max_results: int = 15) -> List[Dict[str, Any]]:
        """Search GitHub Code Search for taste files, strictly filtering for high-star repositories."""
        print(f"[Radar] 🔍 Scanning GitHub Code Search for taste files (min stars >= {self.min_stars})...")
        candidates: List[Dict[str, Any]] = []
        checked: Set[str] = set()
        for query in SEARCH_QUERIES:
            for item in self.api.search_code(query, per_page=10):
                full_name = item.get("repository", {}).get("full_name")
                if not full_name or full_name.lower() in checked:
                    continue
                checked.add(full_name.lower())
                if full_name not in self.db:
                    repo = self.api.get_repo(full_name)
                    if not repo or repo.get("stargazers_count", 0) < self.min_stars:
                        continue
                self._inspect(full_name, "code_search", candidates)
                if len(candidates) >= max_results:
                    return candidates
            time.sleep(1.0)
        return candidates

    def create_pull_request(
        self,
        full_name: str,
        lang: str,
        file_contents: Dict[str, str],
        analysis: Dict[str, Any],
        stars: int,
    ) -> Optional[str]:
        """Automatically create a git branch, commit a discovery, and open a Pull Request."""
        target_dir = resolve_archive_dir(full_name)
        branch_name = f"taste-radar/{target_dir.relative_to('discovered').as_posix()}"

        meta = {
            "repo": full_name,
            "stars": stars,
            "language": lang,
            "archetype": analysis.get("archetype", "Pragmatic Systems"),
            "vibe": analysis.get("one_line_vibe", ""),
            "discovered_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        if (target_dir / "META.json").exists():
            meta = {**read_archive_metadata(target_dir, full_name), **meta}
        write_archive(full_name, file_contents, meta)

        try:
            subprocess.run(["git", "checkout", "-B", branch_name], check=True, capture_output=True)
            subprocess.run(["git", "add", str(target_dir)], check=True, capture_output=True)
            commit_msg = f"feat(taste): archive developer taste from {full_name} (⭐️ {stars:,})"
            subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)
            push_res = subprocess.run(["git", "push", "-u", "origin", branch_name], capture_output=True, text=True, check=False)
            if push_res.returncode != 0:
                print(f"[Radar] Git push note: {push_res.stderr.strip()}", file=sys.stderr)

            pr_title = f"[Taste Discovery] {full_name} (⭐️ {stars:,})"
            pr_body = f"""### 🍷 Automated Taste Discovery

Captured and structured developer taste from [{full_name}](https://github.com/{full_name}).

- **Stars**: ⭐️ **{stars:,}**
- **Archetype**: **{analysis.get('archetype', 'Pragmatic Systems')}**
- **Vibe**: *{analysis.get('one_line_vibe', '')}*
- **Language**: `{lang}`

All raw rule files and metadata have been staged under `{target_dir.as_posix()}/`.
"""
            pr_cmd = [
                "gh", "pr", "create",
                "--repo", self.target_repo,
                "--title", pr_title,
                "--body", pr_body,
                "--draft",
                "--base", "main",
                "--head", branch_name,
            ]
            pr_res = subprocess.run(pr_cmd, capture_output=True, text=True, check=False)
            subprocess.run(["git", "checkout", "main"], capture_output=True)

            if pr_res.returncode == 0:
                pr_url = pr_res.stdout.strip()
                print(f"[Radar] 🚀 Created Pull Request: {pr_url}")
                return pr_url
            else:
                print(f"[Radar] PR creation note: {pr_res.stderr.strip()}", file=sys.stderr)
                return None
        except Exception as e:
            subprocess.run(["git", "checkout", "main"], capture_output=True)
            print(f"[Radar] Failed to create PR: {e}", file=sys.stderr)
            return None

    def process_candidate(self, candidate: Dict[str, Any]) -> bool:
        """Fetch details, run LLM analysis, archive content, and index the discovery."""
        full_name = candidate["repo"]
        files = candidate["files"]
        file_shas = candidate.get("file_shas", {})
        source = candidate.get("source", "unknown")

        print(f"\n[Radar] 🚀 Processing: {full_name} ({', '.join(files)})")

        repo_meta = self.api.get_repo(full_name)
        if not repo_meta:
            self._defer(full_name, "repo metadata unavailable")
            return False

        stars = repo_meta.get("stargazers_count", 0)
        desc = repo_meta.get("description") or "No description provided."
        lang = repo_meta.get("language") or "General"
        repo_url = repo_meta.get("html_url")

        if source != "trending" and stars < self.min_stars:
            print(f"[Radar] ⏩ Skipping {full_name}: {stars} stars < minimum {self.min_stars} (only trending or stars >= {self.min_stars} allowed)")
            return False

        if set(files) != set(file_shas):
            self._defer(full_name, "incomplete candidate manifest")
            return False
        file_contents = self._download(full_name, file_shas)
        if file_contents is None:
            return False
        snapshot = self._snapshot(full_name, file_shas, file_contents)
        substantive = [p for p in files if len(file_contents[p].strip()) >= 50]
        if not substantive:
            print(f"[Radar] No substantive rule found for {full_name}, skipping.")
            return False
        primary_file = next((p for p in substantive if p not in snapshot["context_paths"]), substantive[0])
        primary_content = file_contents[primary_file]
        snippet = extract_highlights(primary_content)

        print(f"[Radar] 🧠 Running LLM analysis on {full_name}...")
        analysis = self.llm.analyze_taste(
            repo=full_name,
            stars=stars,
            description=desc,
            filename=primary_file,
            content=primary_content,
        )

        archetype = analysis.get("archetype", "Pragmatic Systems")
        vibe = analysis.get("one_line_vibe", "")
        highlights = analysis.get("highlights", [])
        assessment = analysis.get("engineering_assessment", "")

        if self.dry_run:
            print(f"[Radar] [Dry-Run] Would index {full_name} (⭐️ {stars:,})")
            print(f"      Archetype: {archetype}")
            print(f"      Vibe: {vibe}")
            print(f"      Preview:\n{snippet[:200]}...\n")
            return True

        common = {
            "stars": stars,
            "language": lang,
            "description": desc,
            "archetype": archetype,
            "vibe": vibe,
            "llm_powered": bool(analysis.get("llm_powered")),
            "analysis_reason": analysis.get("analysis_reason", "unknown"),
            "discovered_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        existing = self.db.get(full_name, {})
        row = {
            **existing, **common, "source": source, "pr_url": None,
            "status": "curated" if existing.get("status") == "curated" else "discovered",
        }
        if failed_analysis(row):
            row["retry_source"] = {"file": primary_file, "sha": file_shas[primary_file]}
        meta = {**common, **snapshot, "url": repo_url, "highlights": highlights, "assessment": assessment}
        self._store_snapshot(full_name, row, file_contents, meta)
        if self.create_pr and self.target_repo and self.save_tastes:
            row["pr_url"] = self.create_pull_request(full_name, lang, file_contents, analysis, stars)
            self._save_db()
        return True

    def _retry_targets(self) -> List[tuple[str, Optional[int]]]:
        pending = []
        for name, row in self.db.items():
            if row.get("status") == "discovered" and failed_analysis(row):
                pending.append((row.get("last_retry_at", row["discovered_at"]), name, None))
            for index, event in enumerate(row.get("evolution_history", [])):
                if (event.get("change", "modified") == "modified" and failed_analysis(event)
                        and event.get("old_sha") and event.get("new_sha") and event["old_sha"] != event["new_sha"]):
                    pending.append((event.get("last_retry_at", event["timestamp"]), name, index))
        return [(name, index) for _, name, index in sorted(pending, key=lambda item: item[0])]

    def _retry_blob(self, name: str, directory: Path, path: str, sha: str, *, local_only: bool = False) -> str:
        git_id(sha)
        if not isinstance(path, str) or not is_rule(path):
            raise ValueError("Invalid rule path")
        local = archive_file(directory, path)
        if local.is_file() and local.stat().st_size <= MAX_BLOB_BYTES:
            data = local.read_bytes()
            if blob_sha(data) == sha:
                return data.decode("utf-8")
        if Path(".git").exists():
            obj = subprocess.run(["git", "cat-file", "blob", sha], capture_output=True, timeout=10)
            if obj.returncode == 0 and len(obj.stdout) <= MAX_BLOB_BYTES and blob_sha(obj.stdout) == sha:
                return obj.stdout.decode("utf-8")
        if local_only:
            raise ValueError("Missing archived blob")
        return self.api.get_file_content(name, path, sha)

    def _discovery_input(
        self, name: str, directory: Path, row: Dict[str, Any], meta: Dict[str, Any]
    ) -> tuple[str, str]:
        if not failed_analysis(meta) or meta["analysis_reason"] != row["analysis_reason"]:
            raise ValueError("Discovery metadata conflict")
        if "retry_source" in row:
            if meta.get("discovered_at") != row["discovered_at"]:
                raise ValueError("Discovery timestamp mismatch")
            source = row["retry_source"]
            return source["file"], self._retry_blob(name, directory, source["file"], source["sha"])
        if row.get("evolution_history"):
            if not Path(".git").exists():
                raise ValueError("Discovery history unavailable")
            filename = (directory / "META.json").as_posix()
            commit = subprocess.check_output(
                ["git", "log", "-1", "--format=%H", "--diff-filter=A", "--", filename], timeout=10, text=True
            ).strip()
            original = json.loads(subprocess.check_output(["git", "show", f"{git_id(commit)}:{filename}"], timeout=10))
            if (original["repo"] != name or original["discovered_at"] != meta["discovered_at"]
                    or not failed_analysis(original)):
                raise ValueError("Original discovery mismatch")
            meta = original
        elif row["file_shas"] != meta["file_shas"] or row["files"] != meta["files"]:
            raise ValueError("Discovery manifest mismatch")
        for path in sorted(meta["files"], key=lambda p: p in meta.get("context_paths", []))[:MAX_BLOBS]:
            content = self._retry_blob(name, directory, path, meta["file_shas"][path], local_only=True)
            if len(content.strip()) >= 50:
                return path, content
        raise ValueError("Missing discovery rule")

    def _retry_one(self, name: str, index: Optional[int]) -> str:
        row = self.db[name].copy()
        record = row if index is None else row["evolution_history"][index].copy()
        meta = None
        try:
            directory = resolve_archive_dir(name)
            if index is None:
                meta = read_archive_metadata(directory, name)
                path, content = self._discovery_input(name, directory, row, meta)
                stars, description = row["stars"], row["description"]
            else:
                path = record["file"]
                old = self._retry_blob(name, directory, path, record["old_sha"])
                new = self._retry_blob(name, directory, path, record["new_sha"])
        except (OSError, KeyError, ValueError, TypeError, http.client.HTTPException, subprocess.SubprocessError) as exc:
            print(f"[Radar] Backfill deferred for {name} ({type(exc).__name__}): original input unavailable", file=sys.stderr)
            outcome = "unavailable"
        else:
            if index is None:
                result = self.llm.analyze_taste(name, stars, description, path, content)
            else:
                old = old.replace("\r\n", "\n").replace("\r", "\n")
                result = self.llm.analyze_evolution(name, path, old, new, retry_failed=True)
            if result.get("llm_powered") is True and result.get("analysis_reason") == "model":
                outcome = "recovered"
                record.pop("last_retry_at", None)
                if meta is not None:
                    profile = {"archetype": result["archetype"], "vibe": result["one_line_vibe"],
                               "llm_powered": True, "analysis_reason": "model"}
                    row.pop("retry_source", None)
                    row.update(profile)
                    meta.update(profile, highlights=result["highlights"], assessment=result["engineering_assessment"])
                else:
                    record.update(llm_powered=True, analysis_reason="model",
                                  summary=result["evolution_summary"], vibe_shift=result["vibe_shift"],
                                  key_changes=result["key_changes"])
            elif index is not None and result.get("analysis_reason") in ("trivial", "identical_prompt_slices"):
                outcome = "deterministic"
                record.pop("last_retry_at", None)
                record.update(analysis_reason=result["analysis_reason"], summary=result["evolution_summary"],
                              vibe_shift=result["vibe_shift"], key_changes=result["key_changes"])
            else:
                outcome = "failed"
        if outcome in ("failed", "unavailable"):
            record["last_retry_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        if index is not None:
            row["evolution_history"] = list(row["evolution_history"])
            row["evolution_history"][index] = record
        update_meta = meta is not None and outcome == "recovered"
        with archive_update(name, {}, meta) if update_meta else nullcontext():
            self._save_db({**self.db, name: row})
            self.db[name] = row
        return outcome

    def _retry_batch(self, targets: List[tuple[str, Optional[int]]], limit: int) -> None:
        stats = {"eligible": len(targets), "attempted": 0, "recovered": 0, "failed": 0,
                 "unavailable": 0, "deterministic": 0}
        deadline = time.monotonic() + 300
        for name, index in targets[:limit]:
            if self.dry_run or not self.save_tastes or not self.llm.is_enabled or time.monotonic() >= deadline:
                break
            if self.llm.analysis_receipt()["blocked_http_status"] is not None:
                break
            outcome = self._retry_one(name, index)
            stats["attempted"] += 1
            stats[outcome] += 1
        stats["remaining"] = len(self._retry_targets())
        self.retry_stats = stats
        print(f"[Radar] Backfill: {json.dumps(stats, sort_keys=True)}")

    def run(
        self, max_new: int = 5, refresh: Optional[List[str]] = None, recheck: int = 0, retry_failed: int = 0
    ) -> Dict[str, Any]:
        if not 0 <= retry_failed <= MAX_RETRIES_PER_SCAN or (refresh and retry_failed):
            raise ValueError("Invalid backfill limit or incompatible targeted refresh")
        self.retry_stats = {}
        targets = self._retry_targets() if retry_failed else []
        print("=" * 60)
        print(" Taste Your Taste - LLM Radar Engine v2.0 Launching ")
        print(f" Time: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
        print(f" Target Repo: {self.target_repo or '(None / Dry Run)'}")
        print(f" Min Stars: {self.min_stars} | Dry Run: {self.dry_run}")
        print(f" LLM configured: {self.llm.is_enabled}")
        print(f" Create PR: {self.create_pr}")
        print("=" * 60)

        self.visited = set()
        self.failed.clear()
        self.source_commits.clear()
        candidates: List[Dict[str, Any]] = []
        if refresh:
            for name in refresh:
                self._inspect(name, "refresh", candidates)
            max_new = len(candidates)
        else:
            if recheck and self.db:
                known = sorted(self.db, key=str.lower)
                day = datetime.datetime.now(datetime.timezone.utc).date().toordinal()
                start = (day * recheck) % len(known)
                for offset in range(min(recheck, len(known))):
                    self._inspect(known[(start + offset) % len(known)], "recheck", candidates)
            if max_new > 0:
                candidates = self.scan_trending()
                if len(candidates) < max_new:
                    candidates.extend(self.scan_popular_repos(max_check=20))
                if len(candidates) < max_new:
                    candidates.extend(self.scan_code_search())
        self.visited = None

        processed_count = 0
        for candidate in candidates:
            if processed_count >= max_new:
                print(f"[Radar] Reached batch limit of {max_new} new candidates.")
                break
            if self.process_candidate(candidate):
                processed_count += 1

        if retry_failed:
            self._retry_batch(targets, retry_failed)
        print("\n" + "=" * 60)
        print(f"[Radar] Run completed! Processed {processed_count} new tastes.")
        receipt = self.llm.analysis_receipt()
        print(f"[Radar] Model analysis: {json.dumps(receipt, sort_keys=True)}")
        print("=" * 60)
        return receipt


def main():
    parser = argparse.ArgumentParser(description="Taste Radar - Track CLAUDE.md and agent rules")
    parser.add_argument("--token", help="GitHub Personal Access Token or GITHUB_TOKEN")
    parser.add_argument(
        "--repo",
        help="Target repository for optional draft PRs (e.g. joe1chief/taste-your-taste)",
        default=os.environ.get("GITHUB_REPOSITORY"),
    )
    parser.add_argument("--db", default="data/seen_repos.json", help="Path to database tracking seen repos")
    parser.add_argument("--min-stars", type=int, default=1000, help="Minimum stars for non-trending candidate repositories")
    parser.add_argument("--limit", type=int, default=5, help="Maximum number of items to process in one run")
    parser.add_argument("--refresh", action="append", metavar="OWNER/REPO", help="Inspect only these repositories (repeatable)")
    parser.add_argument("--recheck", type=int, default=0, help="Rotate through this many known repositories before discovery")
    parser.add_argument("--retry-failed", type=int, default=0, choices=range(MAX_RETRIES_PER_SCAN + 1),
                        help="Retry up to this many previous analysis failures after scanning (default: 0)")
    parser.add_argument("--dry-run", action="store_true", help="Print candidates without modifying state or opening PRs")
    parser.add_argument("--no-save", action="store_true", help="Do not save raw files into discovered/")
    parser.add_argument("--create-pr", action="store_true", help="Automatically create git branch and PR for discovered tastes")
    parser.add_argument("--analysis-receipt", type=Path, help="Write safe per-scan analysis counts to this path")

    args = parser.parse_args()
    if args.recheck < 0 or args.limit < 0 or (args.refresh and (args.recheck or args.retry_failed)):
        parser.error("Use non-negative limits and keep --refresh separate from --recheck and --retry-failed")

    api = GitHubAPI(token=args.token)
    radar = TasteRadar(
        api=api,
        target_repo=args.repo,
        db_path=args.db,
        min_stars=args.min_stars,
        dry_run=args.dry_run,
        save_tastes=not args.no_save,
        create_pr=args.create_pr,
    )
    receipt = radar.run(max_new=args.limit, refresh=args.refresh, recheck=args.recheck, retry_failed=args.retry_failed)
    if radar.failed:
        print(f"[Radar] Incomplete repositories: {', '.join(sorted(radar.failed))}", file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::warning title=Incomplete Radar snapshots::{len(radar.failed)} repositories deferred. See scan log.")
    if args.analysis_receipt:
        args.analysis_receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_ACTIONS") == "true" and receipt["state"] in {"degraded", "not_configured"}:
        print("::warning title=Taste Radar model analysis::Model analysis unavailable or degraded; archive collection used deterministic fallback. See the analysis receipt.")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
            summary.write("### Taste Radar model analysis\n\n")
            summary.write(f"- State: `{receipt['state']}`\n")
            summary.write(f"- Model completed: {receipt['model_completed']} / {receipt['analyses']} analyses\n")
            summary.write(f"- Deterministic: {receipt['deterministic']}\n")
            summary.write(f"- Provider failures: {receipt['provider_failures']} / {receipt['provider_requests']} logical requests\n")
            if receipt["blocked_error_code"]:
                summary.write(f"- Provider error code: `{receipt['blocked_error_code']}`\n")
            for reason, count in receipt["reasons"].items():
                summary.write(f"- `{reason}`: {count}\n")
            if radar.retry_stats:
                summary.write("\n### Historical analysis retries\n\n")
                for key, count in radar.retry_stats.items():
                    summary.write(f"- {key.capitalize()}: {count}\n")
    if args.refresh and radar.failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
