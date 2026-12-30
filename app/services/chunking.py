from app.schemas.knowledge import KnowledgeText


def chunk_markdown(markdown: str, max_chars: int = 800) -> list[KnowledgeText]:
    header, *sections = markdown.split("\n## ")
    title_line, source_line = [line for line in header.splitlines() if line.strip()][:2]
    title = title_line.removeprefix("# ").strip()
    source = source_line.removeprefix("Source:").strip()

    chunks: list[KnowledgeText] = []
    for section in sections:
        heading, _, body = section.partition("\n")
        for part in _split_body(body, max_chars):
            text = f"{title} - {heading.strip()}\n{part}"
            chunks.append(KnowledgeText(text=text, source=source))
    return chunks


def _split_body(body: str, max_chars: int) -> list[str]:
    parts: list[str] = []
    for paragraph in (p.strip() for p in body.split("\n\n")):
        if not paragraph:
            continue
        if parts and len(parts[-1]) + len(paragraph) <= max_chars:
            parts[-1] += f"\n\n{paragraph}"
        else:
            parts.append(paragraph)
    return parts
