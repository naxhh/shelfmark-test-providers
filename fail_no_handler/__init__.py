"""A source with no download handler."""

from shelfmark.plugin_api import (
    Release,
    ReleaseProtocol,
    ReleaseSource,
    register_source,
)


@register_source("fail_no_handler")
class Source(ReleaseSource):
    name = "fail_no_handler"
    display_name = "Fail no handler"

    def is_available(self) -> bool:
        return True

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        return [
            Release(
                source=self.name,
                source_id="one",
                title=f"{plan.manual_query or plan.primary_query or book.title} (test copy)",
                format="epub",
                size="1 KB",
                size_bytes=1024,
                protocol=ReleaseProtocol.HTTP,
                indexer=self.display_name,
                content_type=content_type,
            )
        ]
