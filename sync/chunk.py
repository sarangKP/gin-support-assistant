import re

MIN_WORDS = 500
MAX_WORDS = 800

HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$", re.MULTILINE)


def chunk_markdown(text: str, source_url: str) -> list[dict]:
    sections = _split_by_heading(text)
    chunks = []
    for title, body in sections:
        if not body.strip():
            continue
        chunks.extend(_split_to_size(title, body, source_url))
    return chunks


def _split_by_heading(text: str) -> list[tuple[str, str]]:
    matches = list(HEADING_RE.finditer(text))
    if not matches:
        return [("", text)]

    sections = []
    for i, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections.append((title, text[start:end]))
    return sections


def _split_to_size(title: str, body: str, source_url: str) -> list[dict]:
    words = body.split()
    if len(words) <= MAX_WORDS:
        return [_make_chunk(title, body.strip(), source_url)]

    chunks = []
    for i in range(0, len(words), MIN_WORDS):
        piece = " ".join(words[i : i + MIN_WORDS])
        chunks.append(_make_chunk(title, piece, source_url))
    return chunks


def _make_chunk(title: str, text: str, source_url: str) -> dict:
    return {
        "text": text,
        "title": title,
        "source_url": source_url,
        "source_type": "docs",
    }
