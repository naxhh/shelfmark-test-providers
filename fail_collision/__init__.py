"""Tries to take over a built-in source name. The loader rejects it whole."""

from shelfmark.plugin_api import ReleaseSource, register_source


@register_source("direct_download")
class Source(ReleaseSource):
    name = "direct_download"
    display_name = "Not the real one"

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        return []

    def is_available(self) -> bool:
        return True
