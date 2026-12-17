
from difflib import SequenceMatcher


def detect_changes(old_text: str, new_text: str):
    """Compare two document versions."""

    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()

    matcher = SequenceMatcher(
        None,
        old_lines,
        new_lines,
        autojunk=False
    )

    changes = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        if tag == "equal":
            continue

        old_content = "\n".join(old_lines[i1:i2])
        new_content = "\n".join(new_lines[j1:j2])

        if tag == "insert":
            change_type = "added"

        elif tag == "delete":
            change_type = "removed"

        else:
            change_type = "modified"

        changes.append({
            "type": change_type,
            "old_text": old_content,
            "new_text": new_content,
            "old_line_start": i1 + 1 if i1 < i2 else None,
            "new_line_start": j1 + 1 if j1 < j2 else None
        })

    summary = {
        "total_changes": len(changes),
        "added": sum(1 for c in changes if c["type"] == "added"),
        "removed": sum(1 for c in changes if c["type"] == "removed"),
        "modified": sum(1 for c in changes if c["type"] == "modified")
    }

    return {
        "summary": summary,
        "changes": changes
    }
