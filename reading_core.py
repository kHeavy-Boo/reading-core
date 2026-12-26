"""TTS-independent dictionary reading selection and correction."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

READING_MD = Path(__file__).with_name("MISREAD_WORDS.md")
ACTIVE_HEADER = "## 再生に適用する登録語"


@dataclass(frozen=True)
class ReadingCorrection:
    word: str                  # Original kanji word, e.g. "人気"
    reading: str               # Context-selected reading, e.g. "ひとけ"
    condition: str = "*"



def _check_reading(correction: ReadingCorrection) -> None:
    if not correction.word or not correction.reading or not correction.condition:
        raise ValueError("word, reading and condition cannot be blank")
    if not all("ぁ" <= ch <= "ゖ" or ch == "ー" for ch in correction.reading):
        raise ValueError("reading must contain only hiragana and prolonged vowel marks")


def _is_kanji(char: str) -> bool:
    return "\u3400" <= char <= "\u9fff" or char == "々"


def _safe_spans(text: str, word: str) -> list[tuple[int, int]]:
    """Find occurrences; single kanji rules may match inside compounds."""
    spans = []
    start = 0
    while (start := text.find(word, start)) != -1:
        end = start + len(word)
        if (len(word) == 1 and _is_kanji(word)) or not (_is_kanji(word[0]) and start and _is_kanji(text[start - 1])) and not (
            _is_kanji(word[-1]) and end < len(text) and _is_kanji(text[end])
        ):
            spans.append((start, end))
        start += 1
    return spans


def registered_readings(text: str, md_path: str | Path = READING_MD) -> list[ReadingCorrection]:
    """Read only the registered table, using literal context substring matching.

    Specific context rules take precedence over '*' for the same word.
    """
    path = Path(md_path)
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    active = False
    rules: list[tuple[str, str, str]] = []
    for line in lines:
        stripped = line.strip()
        if stripped == ACTIVE_HEADER:
            active = True
            continue
        if active and stripped.startswith("## "):
            break
        if not active or not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not cells or cells[0] in ("表記", "---") or set(cells[0]) == {"-"}:
            continue
        if len(cells) != 4:
            raise ValueError(f"invalid misread table row: {stripped}")
        word, reading, condition, _note = cells
        if _note == "[無効]" or _note.startswith("[無効] "):
            continue
        if not word or not condition or not reading or condition == "適用条件":
            raise ValueError(f"incomplete misread rule: {stripped}")
        _check_reading(ReadingCorrection(word, reading))
        rules.append((word, reading, condition))

    candidates = []
    for word, reading, condition in rules:
        correction = ReadingCorrection(word, reading, condition)
        for start, end in correction_spans(text, correction):
            candidates.append((start, end, correction))
    selected = []
    for start, end, correction in sorted(candidates, key=lambda item: (
        -len(item[2].word), -(0 if item[2].condition == "*" else len(item[2].condition)), item[0]
    )):
        if any(start < b and a < end for a, b, _ in selected):
            continue
        selected.append((start, end, correction))
    selected.sort(key=lambda item: item[0])
    return list(dict.fromkeys(correction for _, _, correction in selected))


def correction_spans(text: str, correction: ReadingCorrection) -> list[tuple[int, int]]:
    _check_reading(correction)
    spans = _safe_spans(text, correction.word)
    if correction.condition == "*":
        return spans
    contexts = []
    pos = 0
    while (pos := text.find(correction.condition, pos)) != -1:
        contexts.append((pos, pos + len(correction.condition)))
        pos += 1
    return [(a, b) for a, b in spans if any(x <= a and b <= y for x, y in contexts)]


def apply_readings(text: str, corrections: list[ReadingCorrection]) -> str:
    """Return corrected synthesis text without modifying the original."""
    spans = []
    for correction in sorted(corrections, key=lambda c: (-len(c.word), -(0 if c.condition == "*" else len(c.condition)))):
        for start, end in correction_spans(text, correction):
            if not any(start < b and a < end for a, b, _ in spans):
                spans.append((start, end, correction.reading))
    for start, end, reading in sorted(spans, reverse=True):
        text = text[:start] + reading + text[end:]
    return text


def correct_text(text: str, md_path: str | Path = READING_MD) -> str:
    return apply_readings(text, registered_readings(text, md_path))


def correct_text_or_original(text: str, md_path: str | Path = READING_MD, *, on_error=None) -> str:
    """Optional playback fallback; strict correct_text remains available."""
    try:
        return correct_text(text, md_path)
    except (ValueError, OSError) as error:
        if on_error is not None:
            on_error(error)
        return text
