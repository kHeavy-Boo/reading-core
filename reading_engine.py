from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

VOICEVOX_URL = "http://127.0.0.1:50021"
TIMEOUT_SECONDS = 15
from reading_core import READING_MD, ReadingCorrection, registered_readings, apply_readings, correction_spans

def _post_json(url: str, *, params: dict[str, Any], payload: dict | None = None) -> Any:
    query_string = urllib.parse.urlencode(params)
    full_url = f"{url}?{query_string}"
    data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(full_url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as response:
        if payload is None:
            return json.load(response)
        return response.read()


class ReadingEngine:
    def __init__(self, voicevox_url: str = VOICEVOX_URL):
        self.voicevox_url = voicevox_url.rstrip("/")

    def audio_query(self, text: str, speaker: int, speed: float = 1.0) -> dict:
        query = _post_json(
            f"{self.voicevox_url}/audio_query",
            params={"text": text, "speaker": speaker},
        )
        query["speedScale"] = float(speed)
        return query

    def corrected_query(
        self,
        original_text: str,
        correction: ReadingCorrection,
        speaker: int,
        speed: float = 1.0,
    ) -> tuple[str, dict]:
        return self.corrected_query_many(original_text, [correction], speaker, speed)

    def corrected_query_many(self, original_text, corrections, speaker, speed=1.0):
        """Use the generic core and rebuild the VOICEVOX query."""
        if not corrections or any(not correction_spans(original_text, c) for c in corrections):
            raise ValueError("No matching correction")
        spoken = apply_readings(original_text, corrections)
        return spoken, self.audio_query(spoken, speaker=speaker, speed=speed)

    def synthesize(self, query: dict, speaker: int) -> bytes:
        return _post_json(
            f"{self.voicevox_url}/synthesis",
            params={"speaker": speaker},
            payload=query,
        )
