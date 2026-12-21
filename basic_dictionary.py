"""Read-only vocabulary warehouse; never called from the synthesis path."""
import sqlite3
from contextlib import closing
from pathlib import Path

PAGE_SIZE = 200
DB_NAME = "basic_dictionary.sqlite3"


def hiragana(reading):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in reading)


def identifier(value):
    return '"' + value.replace('"', '""') + '"'


def vocabulary_columns(db):
    # Accept the extracted SQLite table without depending on its table name.
    candidates = []
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        columns = {row[1].lower(): row[1] for row in db.execute(f"PRAGMA table_info({identifier(table)})")}
        surface = columns.get("surface") or columns.get("word")
        reading = columns.get("reading")
        if surface and reading:
            candidates.append(tuple(map(identifier, (table, surface, reading))))
    if len(candidates) != 1:
        raise ValueError("基本辞書に表記（surface/word）・読み（reading）の表が必要です")
    return candidates[0]


SORT_ORDERS = ("standard", "short", "long", "word_asc", "word_desc", "reading_asc", "reading_desc")


def search_vocabulary(path, query, offset=0, sort="standard"):
    """Literal substring search; paginate by surface so readings stay together."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        table, surface, reading = vocabulary_columns(db)
        if sort not in SORT_ORDERS:
            raise ValueError("並び順が不正です")
        db.create_function("hiragana", 1, lambda value: hiragana(value) if isinstance(value, str) else None)
        orders = {
            "standard": "CASE WHEN word = ? THEN 0 ELSE 1 END, length(word), kana, word",
            "short": "length(word), kana, word",
            "long": "length(word) DESC, kana, word",
            "word_asc": "word ASC",
            "word_desc": "word DESC",
            "reading_asc": "kana ASC, word",
            "reading_desc": "kana DESC, word",
        }
        params = (query, query, PAGE_SIZE + 1, offset) if sort == "standard" else (query, PAGE_SIZE + 1, offset)
        rows = db.execute(f"""
            WITH matched AS (
                SELECT {surface} AS word, MIN(hiragana({reading})) AS kana
                FROM {table} WHERE typeof({surface})='text' AND instr({surface}, ?) > 0
                GROUP BY {surface}
            ), page AS (
                SELECT word, ROW_NUMBER() OVER (ORDER BY {orders[sort]}) AS position
                FROM matched ORDER BY position LIMIT ? OFFSET ?
            )
            SELECT DISTINCT page.word, source.{reading}, page.position
            FROM page JOIN {table} AS source ON source.{surface} = page.word
            ORDER BY page.position, source.{reading}
        """, params)
        groups = {}
        for word, kana, _ in rows:
            readings = groups.setdefault(word, set())
            if isinstance(kana, str):
                readings.add(hiragana(kana))
    more = len(groups) > PAGE_SIZE
    results = []
    for word, readings in list(groups.items())[:PAGE_SIZE]:
        for kana in sorted(readings):
            results.append(dict(word=word, reading=kana, ambiguous=len(readings) > 1))
    return results, more


def plan_registration(existing, selected):
    """Never choose a reading or overwrite any existing surface automatically."""
    existing_words = {row[0] for row in existing}
    pairs = {}
    for word, reading in selected:
        pairs.setdefault(word, set()).add(reading)
    added, skipped = [], []
    for word, readings in pairs.items():
        if word in existing_words:
            skipped.append(dict(word=word, reason="登録済み"))
        elif len(readings) != 1:
            skipped.append(dict(word=word, reason="複数の読みを選択"))
        else:
            added.append((word, next(iter(readings)), "*", "基本辞書から登録"))
    return added, skipped
