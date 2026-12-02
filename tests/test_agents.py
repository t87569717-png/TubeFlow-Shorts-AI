from tubeflow.agents import ScriptAgent


class DummyDatabase:
    pass


def test_script_validation_accepts_retrieved_reference():
    agent = ScriptAgent(DummyDatabase(), None)
    script = {
        "hook": "یہ کیا حقیقت ہے؟",
        "narration": "مختصر نریشن",
        "scenes": [{"order": 1, "start_seconds": 0, "end_seconds": 30, "urdu_caption": "کیپشن", "roman_urdu_caption": "Caption", "visual_description": "A mountain", "search_keywords": "mountain landscape"}],
        "youtube_title": "ایک دلچسپ حقیقت",
        "description": "تفصیل",
        "hashtags": ["#Shorts"],
        "supporting_references": [{"title": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Test"}],
        "content_type": "factual",
    }
    agent.validate(script, [{"url": "https://en.wikipedia.org/wiki/Test"}], fiction=False)


def test_script_validation_rejects_unknown_reference():
    agent = ScriptAgent(DummyDatabase(), None)
    script = {
        "hook": "hook",
        "narration": "narration",
        "scenes": [{"order": 1, "start_seconds": 0, "end_seconds": 30, "urdu_caption": "", "roman_urdu_caption": "", "visual_description": "", "search_keywords": ""}],
        "youtube_title": "title",
        "description": "description",
        "hashtags": ["#Shorts"],
        "supporting_references": [{"title": "Fabricated", "url": "https://example.invalid/source"}],
        "content_type": "factual",
    }
    try:
        agent.validate(script, [], fiction=False)
    except ValueError:
        return
    raise AssertionError("Unknown factual reference should be rejected")
