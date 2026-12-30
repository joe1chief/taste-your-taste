import json
import os
import urllib.error
import urllib.request
from http.client import HTTPException

from scripts.llm_client import LLMTasteClient


def catalog_status(client: LLMTasteClient) -> str:
    request = urllib.request.Request(f"{client.base_url}/models", headers={"Accept": "application/json"})
    request.add_unredirected_header("Authorization", f"Bearer {client.api_key}")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read(1_000_000))
    except urllib.error.HTTPError as exc:
        return f"http_{exc.code}"
    except (OSError, ValueError, HTTPException):
        return "unavailable"
    models = body.get("data") if isinstance(body, dict) else None
    if not isinstance(models, list) or any(not isinstance(m, dict) or not isinstance(m.get("id"), str) for m in models):
        return "unrecognized"
    return "listed" if any(m["id"] == client.model for m in models) else "not_listed"


def main() -> int:
    override = os.environ.get("RADAR_MODEL")
    client = LLMTasteClient(model=override)
    catalog = None
    if override and client.is_enabled:
        catalog = catalog_status(client)
        print(f"[Radar] catalog={catalog}")
        if catalog != "listed":
            return 1
    client.analyze_taste(
        "example/cli", 1000, "A command-line tool", "AGENTS.md",
        "Run unit tests before committing. Keep errors actionable. Never log credentials. Use typed interfaces.",
    )
    receipt = client.analysis_receipt()
    print(f"[Radar] Model analysis: {json.dumps(receipt, sort_keys=True)}")
    if receipt["blocked_http_status"] == 403:
        print(f"[Radar] denial_hint={client.denial_hint or 'unknown'} catalog={catalog or catalog_status(client)}")
    return 0 if receipt["model_completed"] == 1 else 1


if __name__ == "__main__":
    raise SystemExit(main())
