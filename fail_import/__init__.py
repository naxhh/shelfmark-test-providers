"""Registers a source and then crashes while importing, so the loader has to roll it back."""

from shelfmark.plugin_api import ReleaseSource, register_source


@register_source("fail_import")
class Source(ReleaseSource):
    name = "fail_import"
    display_name = "Fail import"

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        return []

    def is_available(self) -> bool:
        return True


raise RuntimeError("This provider is built to crash on import")
