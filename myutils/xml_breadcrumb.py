"""
Breadcrumb paths for pretty-printed XML lines (used by the Compare diff viewer).

Assumes the text was pretty-printed by our own XML pretty-printer, so each line
holds at most one tag (or an inline element like <offset>375.0</offset>).
"""

import re

# Captures the tag name of an opening/closing/self-closing tag at line start
_TAG_RE = re.compile(r"^<(/?)([A-Za-z_][\w.\-:]*)")


def build_paths(lines):
    """
    Return a list (same length as `lines`) where each item is the list of
    ancestor tags enclosing that line. Example: ['dataentry', 'LMSBwLift', 'Tilt', 'Encoder']

    For a line that opens an element, its own tag is NOT included in its path
    (the path describes where the line lives, not the line itself).
    """
    stack = []
    paths = []

    for line in lines:
        s = line.strip()
        paths.append(list(stack))  # path BEFORE processing this line

        # Skip empty lines, declarations, comments, CDATA, etc.
        if not s or s.startswith(("<?", "<!")):
            continue

        m = _TAG_RE.match(s)
        if not m:
            continue  # plain text content line

        is_closing, tag = m.group(1) == "/", m.group(2)

        if is_closing:
            # Pop up to and including the matching tag (tolerates malformed input)
            if tag in stack:
                while stack and stack.pop() != tag:
                    pass
        elif s.endswith("/>"):
            pass  # self-closing: <tag/>
        elif f"</{tag}>" in s:
            pass  # inline element: <tag>value</tag>
        else:
            stack.append(tag)  # opening tag that stays open

    return paths


def format_breadcrumb(path, max_levels=3, drop_root=True):
    """
    ['dataentry', 'LMSBwLift', 'Tilt', 'Encoder'] -> 'LMSBwLift › Tilt › Encoder'
    Longer paths get a leading ellipsis: '… › Tilt › Encoder › Channel'
    """
    if drop_root and len(path) > 1:
        path = path[1:]
    if not path:
        return ""
    if len(path) > max_levels:
        return "… › " + " › ".join(path[-max_levels:])
    return " › ".join(path)


def breadcrumb_for_line(paths, line_index, **fmt_kwargs):
    """Convenience: formatted breadcrumb for a given line index ('' if out of range)."""
    if 0 <= line_index < len(paths):
        return format_breadcrumb(paths[line_index], **fmt_kwargs)
    return ""