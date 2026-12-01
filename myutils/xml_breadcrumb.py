"""
Structure helpers for one-tag-per-line XML (used by the Compare diff viewer).

Works on pretty-printed XML AND on vendor "XML-like" files with tag names
such as <fork[1]> that strict parsers reject, as long as each line holds at
most one tag (or an inline element like <offset>375.0</offset>).
"""

import re

# Tag name = everything up to whitespace, '>' or '/'.
# Deliberately permissive so names like <fork[1]> are kept whole.
_TAG_RE = re.compile(r"^<(/?)([^\s>/]+)")


def build_structure(lines):
    """
    Return a list (same length as `lines`). Each item is the list of open
    ancestors enclosing that line, as (tag, line_index) tuples, outermost first.

    For a line that opens an element, its own tag is NOT included
    (the path describes where the line lives, not the line itself).
    """
    stack = []
    result = []

    for idx, line in enumerate(lines):
        s = line.strip()
        result.append(list(stack))  # ancestors BEFORE processing this line

        if not s or s.startswith(("<?", "<!")):
            continue  # empty, declaration, comment, CDATA

        m = _TAG_RE.match(s)
        if not m:
            continue  # plain text content line

        is_closing, tag = m.group(1) == "/", m.group(2)

        if is_closing:
            # Pop up to and including the matching tag (tolerates malformed input)
            if any(t == tag for t, _ in stack):
                while stack and stack.pop()[0] != tag:
                    pass
        elif s.endswith("/>"):
            pass  # self-closing
        elif f"</{tag}>" in s:
            pass  # inline element
        else:
            stack.append((tag, idx))  # opening tag that stays open

    return result


def build_paths(lines):
    """Tag names only: [['dataentry', 'Tilt', 'Encoder'], ...]"""
    return [[t for t, _ in anc] for anc in build_structure(lines)]


def build_ancestor_lines(lines):
    """Line indices only: [[0, 140, 141], ...] — where each ancestor opens."""
    return [[i for _, i in anc] for anc in build_structure(lines)]


def format_breadcrumb(path, head=2, tail=3):
    """
    ['dataentry', 'OpenClose4', 'fork[1]', 'AxisControl', 'Bw', 'x']
      -> 'dataentry › OpenClose4 › … › AxisControl › Bw › x'
    Keeps the first `head` and last `tail` levels, elides the middle.
    """
    if len(path) <= head + tail:
        return " › ".join(path)
    return " › ".join(path[:head] + ["…"] + path[-tail:])