from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.metas: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        if "id" in data:
            self.ids.add(data["id"])
        if tag == "a" and "href" in data:
            self.hrefs.append(data["href"])
        if tag == "img" and "src" in data:
            self.srcs.append(data["src"])
        if tag == "meta":
            self.metas.append(data)


def assert_file(path: Path) -> None:
    assert path.exists(), f"Missing required file: {path.relative_to(ROOT)}"
    assert path.stat().st_size > 0, f"Empty required file: {path.relative_to(ROOT)}"


def local_asset_exists(ref: str) -> bool:
    if ref.startswith(("http://", "https://", "mailto:", "#")):
        return True
    clean = ref.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return True
    return (ROOT / clean).exists()


def main() -> None:
    required = [
        ROOT / "index.html",
        ROOT / "styles.css",
        ROOT / "README.md",
        ROOT / "robots.txt",
        ROOT / "assets" / "portrait.jpg",
        ROOT / "assets" / "han-zhengyao-cv-redacted.html",
    ]
    for path in required:
        assert_file(path)

    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "styles.css").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    cv = (ROOT / "assets" / "han-zhengyao-cv-redacted.html").read_text(encoding="utf-8")

    parser = SiteParser()
    parser.feed(html)

    for anchor in ["research", "projects", "awards", "education", "skills", "contact"]:
        assert anchor in parser.ids, f"Missing section id: {anchor}"

    noindex = any(
        meta.get("name", "").lower() == "robots"
        and "noindex" in meta.get("content", "").lower()
        for meta in parser.metas
    )
    assert noindex, "Missing noindex robots meta"
    assert "Disallow: /" in robots, "robots.txt must discourage crawling"

    for ref in parser.hrefs + parser.srcs:
        assert local_asset_exists(ref), f"Broken local asset reference: {ref}"

    sensitive_patterns = [
        rf"{'151'}\s*{'0099'}\s*{'9289'}",
        "".join(["151", "0099", "9289"]),
        rf"{'200' + '6'}[.\-/]?\s*{'01'}[.\-/]?\s*{'09'}",
        "".join(["中共", "预备", "党员"]),
        "".join(["河北省", "邢台市"]),
    ]
    public_text = "\n".join([html, css, readme, cv])
    for pattern in sensitive_patterns:
        assert not re.search(pattern, public_text), f"Sensitive content leaked: {pattern}"

    assert "韩政耀" in html, "Homepage should identify the owner"
    assert "QCM" in html and "FPGA" in html, "Missing QCM/FPGA project content"
    assert "S7-1500" in html and "SINAMICS S120" in html, "Missing Siemens motion-control content"


if __name__ == "__main__":
    main()
