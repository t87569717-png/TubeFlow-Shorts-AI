from __future__ import annotations

import json
import re

from tubeflow.database import Database
from tubeflow.ollama import OllamaClient


NICHE_PROMPTS = {
    "Interesting facts": "surprising verifiable real-world facts",
    "Science and space": "current and established science or astronomy discoveries",
    "History": "important historical events and people",
    "Technology and AI": "recent but established technology and AI concepts",
    "Horror stories": "original fictional horror premises clearly labeled as fiction",
    "Motivation": "original fictional or general motivational narratives without invented biographical claims",
    "Animals and wildlife": "well-documented animal behavior and wildlife facts",
    "Mysteries": "original fictional mystery premises clearly labeled as fiction",
    "Education": "practical learning concepts with factual accuracy",
}


class TopicAgent:
    def __init__(self, db: Database, ollama: OllamaClient) -> None:
        self.db = db
        self.ollama = ollama

    def generate(self, niche: str, custom_niche: str = "") -> list[str]:
        niche_name = custom_niche.strip() if niche == "Custom niche" else niche
        history = self.db.list_topic_history(niche_name)
        system = (
            'You generate YouTube topic ideas. Return exactly one JSON object and nothing else. '
            'Use this exact shape: {"topics":["topic 1","topic 2","topic 3","topic 4","topic 5"]}. '
            'Do not return the input prompt or explanation.'
        )
        prompt = (
            f"Niche: {niche_name}\n"
            f"Topic direction: {NICHE_PROMPTS.get(niche, 'original public-interest topics')}\n"
            f"Avoid these topics: {json.dumps(history, ensure_ascii=False)}\n"
            "Generate exactly five different, concise, clickable, unique topic suggestions. "
            "Return only the JSON object."
        )
        topic_schema = {
            "type": "object",
            "properties": {"topics": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "string", "minLength": 3}}},
            "required": ["topics"],
            "additionalProperties": False,
        }
        result = self.ollama.generate_json(system, prompt, format_schema=topic_schema)
        raw = result.get("topics", [])
        if not isinstance(raw, list):
            return []
        cleaned: list[str] = []
        seen = {topic.casefold() for topic in history}
        for item in raw:
            topic = item.strip() if isinstance(item, str) else ""
            topic = re.sub(r"\s+", " ", topic)
            if topic and topic.casefold() not in seen:
                cleaned.append(topic)
                seen.add(topic.casefold())
        cleaned = cleaned[:5]
        if cleaned:
            self.db.record_topics(niche_name, cleaned)
        return cleaned


class ScriptAgent:
    REQUIRED_SCENE_KEYS = {"order", "start_seconds", "end_seconds", "urdu_caption", "roman_urdu_caption", "visual_description", "search_keywords"}

    def __init__(self, db: Database, ollama: OllamaClient) -> None:
        self.db = db
        self.ollama = ollama

    def generate(self, job: dict, sources: list[dict]) -> dict:
        fiction = job["niche"].lower() in {"horror stories", "mysteries"}
        system = (
            "Return only valid JSON. Generate a natural Pakistani Urdu YouTube Short. "
            "Never invent citations or factual claims. For factual topics, use only the supplied supporting references. "
            "For fictional topics, clearly label the narration as fictional and do not present it as fact."
        )
        prompt = json.dumps(
            {
                "title": job["title"],
                "niche": job["niche"],
                "topic": job["topic"],
                "duration_seconds": job["duration"],
                "subtitle_style": job["language_mode"],
                "fictional": fiction,
                "supporting_sources": sources,
                "required_schema": {
                    "hook": "short Urdu opening hook",
                    "narration": "complete natural Pakistani Urdu narration",
                    "scenes": [{"order": 1, "start_seconds": 0, "end_seconds": 10, "urdu_caption": "", "roman_urdu_caption": "", "visual_description": "", "search_keywords": "english keywords"}],
                    "youtube_title": "",
                    "description": "",
                    "hashtags": ["#Shorts"],
                    "supporting_references": [{"title": "", "url": ""}],
                    "content_type": "fiction" if fiction else "factual",
                },
            },
            ensure_ascii=False,
        )
        scene_schema = {
            "type": "object",
            "properties": {
                "order": {"type": "integer"}, "start_seconds": {"type": "integer"}, "end_seconds": {"type": "integer"},
                "urdu_caption": {"type": "string"}, "roman_urdu_caption": {"type": "string"},
                "visual_description": {"type": "string"}, "search_keywords": {"type": "string"},
            },
            "required": ["order", "start_seconds", "end_seconds", "urdu_caption", "roman_urdu_caption", "visual_description", "search_keywords"],
            "additionalProperties": False,
        }
        reference_schema = {
            "type": "object",
            "properties": {"title": {"type": "string"}, "url": {"type": "string"}},
            "required": ["title", "url"],
            "additionalProperties": False,
        }
        script_schema = {
            "type": "object",
            "properties": {
                "hook": {"type": "string"}, "narration": {"type": "string"}, "scenes": {"type": "array", "minItems": 1, "items": scene_schema},
                "youtube_title": {"type": "string"}, "description": {"type": "string"}, "hashtags": {"type": "array", "items": {"type": "string"}},
                "supporting_references": {"type": "array", "items": reference_schema}, "content_type": {"type": "string", "enum": ["fiction", "factual"]},
            },
            "required": ["hook", "narration", "scenes", "youtube_title", "description", "hashtags", "supporting_references", "content_type"],
            "additionalProperties": False,
        }
        result = self.ollama.generate_json(system, prompt, format_schema=script_schema)
        self.validate(result, sources, fiction)
        return result

    def validate(self, script: dict, sources: list[dict], fiction: bool) -> None:
        required = {"hook", "narration", "scenes", "youtube_title", "description", "hashtags", "supporting_references", "content_type"}
        missing = required - set(script)
        if missing:
            raise ValueError(f"Structured script missing fields: {', '.join(sorted(missing))}")
        if not isinstance(script["scenes"], list) or not script["scenes"]:
            raise ValueError("Structured script must contain at least one scene.")
        for scene in script["scenes"]:
            if not isinstance(scene, dict) or not self.REQUIRED_SCENE_KEYS.issubset(scene):
                raise ValueError("A scene is missing required scene fields.")
        if not fiction:
            allowed_urls = {source["url"] for source in sources}
            refs = script["supporting_references"]
            if not isinstance(refs, list):
                raise ValueError("Supporting references must be a list.")
            for ref in refs:
                if not isinstance(ref, dict) or ref.get("url") not in allowed_urls:
                    raise ValueError("Factual script references must use a retrieved source URL.")
        expected_type = "fiction" if fiction else "factual"
        if script["content_type"] != expected_type:
            raise ValueError("Script content_type does not match the niche classification.")
