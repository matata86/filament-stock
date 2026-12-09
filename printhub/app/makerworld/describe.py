"""Design description and gallery from MakerWorld HTML: plain text only, never pass the HTML on."""
import re
from html.parser import HTMLParser

from .urls import host_allowed

BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "blockquote", "pre", "hr"}
MAX_PARAS, MAX_CHARS, MAX_PICS = 60, 2000, 40
_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paras, self.cur, self.imgs, self.skip = [], [], [], 0

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self.cur)).strip()
        if t:
            self.paras.append(t[:MAX_CHARS])
        self.cur = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "img":
            src = dict(attrs).get("src")
            if src:
                self.imgs.append(src)
        elif tag in BLOCK:
            self._flush()
        if tag == "li":
            self.cur.append("• ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self._flush()

    def handle_data(self, data):
        if not self.skip:
            self.cur.append(data)


def html_text(html) -> tuple[list[str], list[str]]:
    """-> (paragraphs, img srcs)."""
    if not isinstance(html, str) or not html:
        return [], []
    p = _Text()
    p.feed(html)
    p.close()
    p._flush()
    return p.paras[:MAX_PARAS], p.imgs


def description(d: dict) -> tuple[list[str], bool]:
    """Original text; the translated one when the original is mostly CJK. -> (paragraphs, translated)."""
    orig, _ = html_text(d.get("summary"))
    tr, _ = html_text(d.get("summaryTranslated"))
    text = " ".join(orig)
    if tr and text and len(_CJK.findall(text)) > len(text) / 4:
        return tr, True
    return orig or tr, not orig and bool(tr)


def gallery(d: dict) -> list[str]:
    ext = d.get("designExtension") if isinstance(d.get("designExtension"), dict) else {}
    urls = [d.get("coverUrl") or d.get("cover")]
    for key in ("design_pictures", "real_pictures"):
        urls += [p.get("url") for p in ext.get(key) or [] if isinstance(p, dict)]
    urls += html_text(d.get("summary"))[1]
    out = []
    for u in urls:
        if isinstance(u, str) and host_allowed(u) and u not in out:
            out.append(u)
    return out[:MAX_PICS]


def author(d: dict) -> str:
    a = d.get("designCreator") or d.get("creator") or {}
    return str(a.get("name") or "") if isinstance(a, dict) else str(a or "")
