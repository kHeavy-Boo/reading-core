"""Host-independent Markdown dictionary management."""
import os
import tempfile
import threading
from pathlib import Path
from basic_dictionary import plan_registration

def save_dictionary(path, lines):
    """Replace the dictionary atomically and clean up temporary files."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
            temporary = Path(output.name)
            output.writelines(lines)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def validate_dictionary_fields(word, reading, condition):
    if any(not value or len(value) > 200 or any(ch in value for ch in "|\r\n") for value in (word, reading, condition)):
        return "空欄・改行・縦線は登録できません"
    if not all("ぁ" <= ch <= "ゖ" or ch == "ー" for ch in reading):
        return "読みはひらがなで入力してください"
    if condition != "*" and word not in condition:
        return "適用条件には表記を含めてください"
    return None


def same_priority_conflict(cells, word, reading, condition):
    return (cells[0] == word and cells[1] != reading and cells[2] != "*"
            and condition != "*" and len(cells[2]) == len(condition))


def dictionary_table_rows(lines):
    start = next(i for i, line in enumerate(lines) if line.strip() == "## 再生に適用する登録語")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return [i for i in range(start + 1, end) if lines[i].strip().startswith("|")]



def migration_rows(text):
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == "## 再生に適用する登録語"]
    if len(starts) != 1:
        raise ValueError("辞書の見出しが不正です")
    start = starts[0]
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    rows = [i for i in range(start + 1, end) if lines[i].strip().startswith("|")]
    if len(rows) < 2:
        raise ValueError("辞書の表が不正です")
    rules = []
    for i in rows[2:]:
        cells = tuple(c.strip() for c in lines[i].strip().strip("|").split("|"))
        if len(cells) != 4:
            raise ValueError("辞書の列数が不正です")
        word, reading, condition, note = cells
        if any(not v or len(v) > 200 for v in cells[:3]) or not all("ぁ" <= c <= "ゖ" or c == "ー" for c in reading) or (condition != "*" and word not in condition):
            raise ValueError("辞書の登録語が不正です")
        rules.append(cells)
    return lines, rows[-1] + 1, rules




class Dictionary:
    """Use a caller-selected dictionary path; serialize writes in this process."""
    _lock = threading.RLock()

    def __init__(self, path):
        self.path = Path(path)

    def export(self):
        with self._lock:
            return self.path.read_text(encoding="utf-8")

    def list(self):
        return migration_rows(self.export())[2]

    @staticmethod
    def _validate(rule):
        if len(rule) != 4 or any(not isinstance(v, str) for v in rule):
            raise ValueError("Four string fields required")
        error = validate_dictionary_fields(*rule[:3])
        if error or any(c in rule[3] for c in "|\r\n"):
            raise ValueError(error or "Invalid note")

    @staticmethod
    def _check(existing, rule):
        for old in existing:
            if (old[0] == rule[0] and old[2] == rule[2]) or same_priority_conflict(old, *rule[:3]):
                raise ValueError("Conflicting dictionary rule: " + rule[0])

    def _merge(self, incoming, backup=False):
        with self._lock:
            original = self.export()
            lines, insert_at, existing = migration_rows(original)
            added = []
            for rule in incoming:
                rule = tuple(rule)
                self._validate(rule)
                if rule in existing:
                    continue
                self._check(existing, rule)
                existing.append(rule)
                added.append(rule)
            if added:
                if backup:
                    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, prefix="MISREAD_WORDS-backup-", suffix=".md", delete=False) as out:
                        out.write(original)
                if insert_at and not lines[insert_at-1].endswith(("\n", "\r")):
                    lines[insert_at-1] += "\n"
                lines[insert_at:insert_at] = ["| " + " | ".join(rule) + " |\n" for rule in added]
                save_dictionary(self.path, lines)
            return len(added)

    def register(self, word, reading, condition="*", note="利用者登録"):
        return self._merge([(word, reading, condition, note)])

    def import_text(self, text):
        return self._merge(migration_rows(text.lstrip("\ufeff"))[2], backup=True)

    def register_selected(self, selected):
        with self._lock:
            pairs = list(selected)
            for word, reading in pairs:
                self._validate((word, reading, "*", ""))
            added, skipped = plan_registration(self.list(), pairs)
            return self._merge(added), skipped

    def _change(self, target, replacement):
        with self._lock:
            lines, _, rules = migration_rows(self.export())
            target = tuple(target)
            if rules.count(target) != 1:
                raise ValueError("Target is not unique")
            index = rules.index(target)
            row = dictionary_table_rows(lines)[index+2]
            if replacement is None:
                del lines[row]
            else:
                replacement = tuple(replacement)
                self._validate(replacement)
                self._check(rules[:index]+rules[index+1:], replacement)
                lines[row] = "| " + " | ".join(replacement) + " |\n"
            save_dictionary(self.path, lines)

    def edit(self, target, word, reading, condition="*"):
        self._change(target, (word, reading, condition, target[3]))

    def delete(self, target):
        self._change(target, None)

    def toggle(self, target):
        note = target[3]
        note = note[len("[無効]"):].lstrip() if note == "[無効]" or note.startswith("[無効] ") else ("[無効] " + note).rstrip()
        self._change(target, (*target[:3], note))
