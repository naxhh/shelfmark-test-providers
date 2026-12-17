"""Demo provider: configurable canned search results and a download that is a small EPUB."""

import zipfile
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING

from shelfmark.plugin_api import (
    TMP_DIR,
    ActionButton,
    BookMetadata,
    CheckboxField,
    DownloadHandler,
    DownloadTask,
    HandoffResult,
    HeadingField,
    NumberField,
    Release,
    ReleaseProtocol,
    ReleaseSearchPlan,
    ReleaseSource,
    SelectField,
    SettingsField,
    TextField,
    build_filename,
    config,
    register_handler,
    register_settings,
    register_source,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from threading import Event

STYLES = {
    "as_is": lambda text: text,
    "upper": str.upper,
    "lower": str.lower,
}


def book_text() -> str:
    style = str(config.get("DEMO_BOOK_STYLE", "as_is"))
    text = str(config.get("DEMO_BOOK_TEXT", "Hello from the demo provider"))
    return STYLES.get(style, STYLES["as_is"])(text)


_CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>"""

_OPF = """<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="id">{identifier}</dc:identifier>
    <dc:title>{title}</dc:title>
    <dc:creator>{author}</dc:creator>
    <dc:language>en</dc:language>
    <meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine>
    <itemref idref="chapter"/>
  </spine>
</package>"""

_XHTML = """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>{title}</title></head>
<body>{body}</body>
</html>"""


def write_epub(path: Path, *, title: str, author: str, text: str) -> None:
    """A small valid EPUB whose only chapter is ``text``."""
    title, author, text = escape(title), escape(author), escape(text)
    nav = _XHTML.format(
        title=title,
        body='<nav epub:type="toc"><ol><li><a href="chapter.xhtml">'
        + title
        + "</a></li></ol></nav>",
    )
    chapter = _XHTML.format(title=title, body=f"<h1>{title}</h1><p>{text}</p>")
    with zipfile.ZipFile(path, "w") as epub:
        epub.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        epub.writestr("META-INF/container.xml", _CONTAINER)
        epub.writestr("content.opf", _OPF.format(identifier=path.stem, title=title, author=author))
        epub.writestr("nav.xhtml", nav)
        epub.writestr("chapter.xhtml", chapter)


def _show_text(current_values: dict | None = None) -> dict:
    return {"success": True, "message": f"The book will say: {book_text()}"}


@register_settings("demo_book_config", "Demo book", icon="download", order=48)
def demo_settings() -> list[SettingsField]:
    return [
        HeadingField(
            key="demo_book_heading",
            title="Demo book",
            description="A test provider. Its download is a small EPUB holding the text below.",
        ),
        CheckboxField(
            key="DEMO_BOOK_ENABLED",
            label="Enable the demo provider",
            description="Off by default; the source only appears in searches when this is on.",
            default=False,
        ),
        TextField(
            key="DEMO_BOOK_TEXT",
            label="Text of the book",
            description="Written into the downloaded EPUB.",
            default="Hello from the demo provider",
            show_when={"field": "DEMO_BOOK_ENABLED", "value": True},
        ),
        SelectField(
            key="DEMO_BOOK_STYLE",
            label="Text style",
            options=[
                {"value": "as_is", "label": "As written"},
                {"value": "upper", "label": "UPPERCASE"},
                {"value": "lower", "label": "lowercase"},
            ],
            default="as_is",
            show_when={"field": "DEMO_BOOK_ENABLED", "value": True},
        ),
        NumberField(
            key="DEMO_BOOK_RESULTS",
            label="Results per search",
            default=3,
            min_value=1,
            max_value=10,
            show_when={"field": "DEMO_BOOK_ENABLED", "value": True},
        ),
        ActionButton(
            key="show_demo_text",
            label="Show the text",
            description="Reads the saved settings and reports what the book will say.",
            callback=_show_text,
        ),
    ]


@register_source("demo_book")
class DemoBookSource(ReleaseSource):
    name = "demo_book"
    display_name = "Demo book"

    def is_available(self) -> bool:
        return bool(config.get("DEMO_BOOK_ENABLED", False))

    def search(
        self,
        book: BookMetadata,
        plan: ReleaseSearchPlan,
        *,
        expand_search: bool = False,
        content_type: str = "ebook",
    ) -> list[Release]:
        query = plan.manual_query or plan.primary_query or book.title
        count = int(config.get("DEMO_BOOK_RESULTS", 3))
        return [
            Release(
                source=self.name,
                source_id=f"demo-book-{index}",
                title=f"{query} (demo copy {index})",
                format="epub",
                size=f"{index} KB",
                size_bytes=index * 1024,
                protocol=ReleaseProtocol.HTTP,
                indexer="Demo book",
                content_type=content_type,
            )
            for index in range(1, count + 1)
        ]


@register_handler("demo_book")
class DemoBookHandler(DownloadHandler):
    def download(
        self,
        task: DownloadTask,
        cancel_flag: "Event",
        progress_callback: "Callable[[float], None]",
        status_callback: "Callable[[str, str | None], None]",
    ) -> str | HandoffResult | None:
        if cancel_flag.is_set():
            status_callback("cancelled", "Cancelled")
            return None
        status_callback("downloading", "")
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        path = TMP_DIR / build_filename(task.title, task.author, task.year, "epub")
        write_epub(path, title=task.title, author=task.author or "Demo", text=book_text())
        progress_callback(100.0)
        return str(path)

    def cancel(self, task_id: str) -> bool:
        return False
