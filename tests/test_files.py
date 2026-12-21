# tests/test_files.py
from pathlib import Path

from chef.files import find_frontmatter


def test_find_header_small_html(tmp_path: Path):
    path = tmp_path / "page.html"
    contents = "<!-- +++\ntitle: Home\nauthor: Jane\n+++ -->\nrest of the content"
    path.write_text(contents, encoding="utf-8")

    header, body = find_frontmatter(path)

    assert header == "title: Home\nauthor: Jane"
    assert body == "rest of the content"


def test_find_header_small_md(tmp_path: Path):
    path = tmp_path / "page.md"
    contents = "+++\ntitle: Home\nauthor: Jane\n+++\nrest of the content"
    path.write_text(contents, encoding="utf-8")

    header, body = find_frontmatter(path)

    assert header == "title: Home\nauthor: Jane"
    assert body == "rest of the content"


def test_find_header_large_file(tmp_path: Path):
    path = tmp_path / "page.html"
    header = "A" * 1024 * 5
    contents = "<!-- +++\n" + header + "\n+++ -->\nrest of the content"
    path.write_text(contents, encoding="utf-8")

    found_header, body = find_frontmatter(path)

    assert found_header == header
    assert body == "rest of the content"
