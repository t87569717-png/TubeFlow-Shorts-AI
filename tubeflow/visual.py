from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from tubeflow.ollama import OllamaClient


NICHE_PRESETS = {
    "Interesting facts": {"visual_types": ["real footage", "photography", "motion graphics"], "direction": "Use engaging footage, bold comparisons and clear numerical overlays."},
    "Science and space": {"visual_types": ["scientific photography", "diagram", "motion graphics"], "direction": "Prefer scientific imagery, diagrams and labelled explanatory graphics."},
    "History": {"visual_types": ["authentic archival imagery", "map", "labelled reconstruction"], "direction": "Use authentic historical imagery, maps and clearly labelled reconstructions."},
    "Technology and AI": {"visual_types": ["device footage", "interface screenshot", "technical illustration"], "direction": "Use devices, interfaces and modern technical illustrations."},
    "Horror stories": {"visual_types": ["atmospheric photography", "suspenseful footage", "motion graphics"], "direction": "Use dark atmospheric backgrounds with restrained suspense cues."},
    "Motivation": {"visual_types": ["cinematic footage", "photography", "text overlay"], "direction": "Use emotional, cinematic footage and uplifting but relevant action."},
    "Animals and wildlife": {"visual_types": ["wildlife photography", "wildlife footage", "diagram"], "direction": "Prefer authentic animal behaviour and habitat footage."},
    "Mysteries": {"visual_types": ["cinematic footage", "map", "documentary photography"], "direction": "Use clue-focused visuals, maps and documentary-style imagery."},
    "Education": {"visual_types": ["diagram", "illustration", "real footage"], "direction": "Use explanatory diagrams, labelled illustrations and concrete examples."},
}

ALLOWED_WIKIMEDIA_LICENSE_TOKENS = ("cc-by", "cc0", "public domain", "pd-art", "creativecommons")


class MediaError(RuntimeError):
    pass


class VisualAgent:
    def __init__(self, ollama: OllamaClient) -> None:
        self.ollama = ollama

    def plan(self, job: dict, timed_scenes: list[dict]) -> list[dict]:
        preset = NICHE_PRESETS.get(job["niche"], {"visual_types": ["photography", "illustration", "motion graphics"], "direction": "Use relevant configurable visuals matched to the custom niche."})
        scene_schema = {
            "type": "object",
            "properties": {
                "scene_number": {"type": "integer", "minimum": 1},
                "subject": {"type": "string"}, "location": {"type": "string"}, "action": {"type": "string"},
                "environment": {"type": "string"}, "mood": {"type": "string"},
                "visual_type": {"type": "string", "enum": ["real footage", "photography", "illustration", "motion graphics", "animated diagram", "manual_review"]},
                "visual_direction": {"type": "string"},
                "search_queries": {"type": "array", "minItems": 3, "maxItems": 5, "items": {"type": "string", "minLength": 3}},
            },
            "required": ["scene_number", "subject", "location", "action", "environment", "mood", "visual_type", "visual_direction", "search_queries"],
            "additionalProperties": False,
        }
        result_schema = {
            "type": "object",
            "properties": {"scenes": {"type": "array", "minItems": 1, "items": scene_schema}},
            "required": ["scenes"], "additionalProperties": False,
        }
        scenes_prompt = [{"scene_number": scene["order"], "narration": scene["urdu_caption"], "start_seconds": scene["start_seconds"], "end_seconds": scene["end_seconds"]} for scene in timed_scenes]
        prompt = json.dumps({"niche": job["niche"], "topic": job["topic"], "preset": preset, "scenes": scenes_prompt}, ensure_ascii=False)
        system = (
            "Return only valid JSON. Plan vertical YouTube Shorts visuals for these Urdu narration scenes. "
            "Consider previous and following scenes for continuity. Generate English-only search queries. "
            "Do not claim that you inspect images. Use manual_review if context is unclear."
        )
        result = self.ollama.generate_json(system, prompt, retries=1, format_schema=result_schema)
        plans = result.get("scenes", [])
        if not isinstance(plans, list) or len(plans) != len(timed_scenes):
            raise MediaError("Visual agent returned an invalid scene count.")

        output = []
        for index, plan in enumerate(plans):
            timed = timed_scenes[index]
            if not isinstance(plan, dict):
                raise MediaError("Visual agent returned an invalid scene object.")
            queries = plan.get("search_queries", [])
            queries = [str(query).strip() for query in queries if str(query).strip()][:5]
            if len(queries) < 3:
                raise MediaError("Visual agent did not return three to five search queries.")
            output.append({
                "scene_number": timed["order"],
                "narration": timed["urdu_caption"],
                "roman_narration": timed.get("roman_urdu_caption", ""),
                "start_seconds": timed["start_seconds"],
                "end_seconds": timed["end_seconds"],
                "subject": plan["subject"], "location": plan["location"], "action": plan["action"],
                "environment": plan["environment"], "mood": plan["mood"],
                "visual_type": plan["visual_type"], "visual_direction": plan["visual_direction"],
                "search_queries": queries,
            })
        return output


class WikimediaProvider:
    def __init__(self, timeout: float = 20.0) -> None:
        self.timeout = timeout

    def search(self, query: str, limit: int = 8) -> list[dict]:
        endpoint = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query", "generator": "search", "gsrnamespace": 6, "gsrsearch": f"file:{query}",
            "gsrlimit": limit, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime|mediatype",
            "iiurlwidth": 900, "format": "json",
        }
        try:
            response = httpx.get(endpoint, params=params, headers={"User-Agent": "TubeFlow-Shorts-AI/4.0"}, timeout=self.timeout)
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})
        except (httpx.HTTPError, ValueError, json.JSONDecodeError):
            try:
                url_params = "&".join(f"{quote(str(k))}={quote(str(v))}" for k, v in params.items())
                completed = subprocess.run(["curl", "-fsS", "-A", "TubeFlow-Shorts-AI/4.0", f"{endpoint}?{url_params}"], capture_output=True, text=True, timeout=30, check=True)
                pages = json.loads(completed.stdout).get("query", {}).get("pages", {})
            except (subprocess.SubprocessError, json.JSONDecodeError):
                return []

        candidates = []
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            ext = info.get("extmetadata", {})
            license_name = ext.get("LicenseShortName", {}).get("value", "")
            license_url = ext.get("LicenseUrl", {}).get("value", "")
            license_text = f"{license_name} {license_url}".lower()
            if not license_name or not any(token in license_text for token in ALLOWED_WIKIMEDIA_LICENSE_TOKENS):
                continue
            mime = info.get("mime", "")
            if mime in {"application/pdf", "image/svg+xml"}:
                continue
            if mime.startswith("image/"):
                media_type = "image"
            elif mime.startswith("video/"):
                media_type = "video"
            else:
                continue
            if not (info.get("thumburl") or info.get("url")):
                continue
            candidates.append({
                "asset_id": f"commons-{page.get('pageid')}", "provider": "wikimedia", "source_url": info.get("descriptionurl") or page.get("fullurl", ""),
                "title": page.get("title", ""), "description": ext.get("ImageDescription", {}).get("value", ""),
                "creator": ext.get("Artist", {}).get("value", "Unknown creator"), "license_name": license_name,
                "license_url": license_url, "attribution": ext.get("Credit", {}).get("value", ""),
                "width": info.get("width"), "height": info.get("height"), "media_type": media_type,
                "download_url": info.get("thumburl") or info.get("url"), "search_query": query,
                "commercial_allowed": 1,
            })
        return candidates


class PexelsProvider:
    def __init__(self, api_key: str | None) -> None:
        self.api_key = api_key

    def available(self) -> bool:
        return bool(self.api_key)

    def search(self, query: str, limit: int = 8) -> list[dict]:
        if not self.available():
            return []
        headers = {"Authorization": self.api_key}
        candidates = []
        try:
            response = httpx.get("https://api.pexels.com/v1/search", headers=headers, params={"query": query, "per_page": limit}, timeout=20)
            response.raise_for_status()
            for photo in response.json().get("photos", []):
                candidates.append({
                    "asset_id": f"pexels-photo-{photo['id']}", "provider": "pexels", "source_url": photo.get("url", ""),
                    "creator": photo.get("photographer", "Unknown creator"), "license_name": "Pexels License",
                    "license_url": "https://www.pexels.com/license/", "attribution": photo.get("photographer", ""),
                    "width": photo.get("width"), "height": photo.get("height"), "media_type": "image",
                    "download_url": photo.get("src", {}).get("original"), "search_query": query,
                    "commercial_allowed": 1,
                })
        except httpx.HTTPError:
            return []
        return candidates

    def search_videos(self, query: str, limit: int = 8) -> list[dict]:
        if not self.available():
            return []
        headers = {"Authorization": self.api_key}
        candidates = []
        try:
            response = httpx.get("https://api.pexels.com/videos/search", headers=headers, params={"query": query, "per_page": limit}, timeout=20)
            response.raise_for_status()
            for video in response.json().get("videos", []):
                files = video.get("video_files", [])
                selected = next((item for item in files if item.get("quality") == "hd"), files[0] if files else None)
                if not selected:
                    continue
                image = video.get("image") or ""
                candidates.append({
                    "asset_id": f"pexels-video-{video['id']}", "provider": "pexels", "source_url": video.get("url", ""),
                    "creator": video.get("user", {}).get("name", "Unknown creator"), "license_name": "Pexels License",
                    "license_url": "https://www.pexels.com/license/", "attribution": video.get("user", {}).get("name", ""),
                    "width": selected.get("width") or video.get("width"), "height": selected.get("height") or video.get("height"),
                    "media_type": "video", "video_duration": video.get("duration"), "download_url": selected.get("link"),
                    "search_query": query, "commercial_allowed": 1, "preview_url": image,
                })
        except httpx.HTTPError:
            return []
        return candidates


def rank_candidates(candidates: list[dict], query: str) -> list[dict]:
    terms = set(query.lower().split())
    for candidate in candidates:
        text = f"{candidate.get('title', '')} {candidate.get('description', '')} {candidate.get('source_url', '')} {candidate.get('search_query', '')}".lower()
        relevance = sum(1 for term in terms if term in text)
        width = int(candidate.get("width") or 0)
        height = int(candidate.get("height") or 0)
        vertical = height > width
        resolution = min(width * height / 2_000_000, 1.0)
        candidate["rank_score"] = round(relevance * 2 + (1.5 if vertical else 0) + resolution + (1.0 if candidate.get("commercial_allowed") else 0), 3)
    return sorted(candidates, key=lambda item: item["rank_score"], reverse=True)


def safe_project_asset_path(job_id: int, scene_number: int, filename: str) -> Path:
    clean_name = Path(filename).name
    if clean_name in {"", ".", ".."}:
        raise MediaError("Unsafe asset filename.")
    path = Path("media") / f"job_{job_id}" / "scenes" / f"scene-{scene_number:03d}" / clean_name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def download_asset(candidate: dict, job_id: int, scene_number: int, storage_limit_mb: int = 2048) -> dict:
    url = candidate.get("download_url")
    if not url:
        raise MediaError("Candidate has no downloadable URL.")
    existing = list(Path("media").glob("**/*"))
    used_mb = sum(path.stat().st_size for path in existing if path.is_file()) / (1024 * 1024)
    if used_mb >= storage_limit_mb:
        raise MediaError("Media storage limit reached.")

    suffix = Path(url.split("?")[0]).suffix.lower() or (".mp4" if candidate["media_type"] == "video" else ".jpg")
    target = safe_project_asset_path(job_id, scene_number, f"asset-{candidate['asset_id']}{suffix}")
    try:
        response = httpx.get(url, headers={"User-Agent": "TubeFlow-Shorts-AI/4.0"}, timeout=60)
        response.raise_for_status()
        content = response.content
    except httpx.HTTPError:
        try:
            completed = subprocess.run(
                ["curl", "-fL", "-A", "TubeFlow-Shorts-AI/4.0", url],
                capture_output=True,
                timeout=120,
                check=True,
            )
            content = completed.stdout
        except subprocess.SubprocessError as exc:
            raise MediaError(f"Asset download failed after HTTP and curl attempts: {exc}")

    if len(content) > storage_limit_mb * 1024 * 1024:
        raise MediaError("Downloaded asset exceeds the configured storage limit.")
    if used_mb + len(content) / (1024 * 1024) > storage_limit_mb:
        raise MediaError("Asset would exceed the configured storage limit.")

    checksum = hashlib.sha256(content).hexdigest()
    for existing_path in Path("media").glob("**/*"):
        if existing_path.is_file():
            try:
                if hashlib.sha256(existing_path.read_bytes()).hexdigest() == checksum:
                    return {**candidate, "local_path": str(existing_path), "checksum": checksum, "file_size": len(content), "download_status": "duplicate-cache"}
            except OSError:
                continue

    target.write_bytes(content)
    return {**candidate, "local_path": str(target), "checksum": checksum, "file_size": len(content), "download_status": "downloaded"}
