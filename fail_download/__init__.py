"""Search works; the download raises."""

from shelfmark.plugin_api import (
    DownloadHandler,
    Release,
    ReleaseProtocol,
    ReleaseSource,
    register_handler,
    register_source,
)


@register_source("fail_download")
class Source(ReleaseSource):
    name = "fail_download"
    display_name = "Fail download"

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


@register_handler("fail_download")
class Handler(DownloadHandler):
    def download(self, task, cancel_flag, progress_callback, status_callback):
        status_callback("downloading", "")
        raise RuntimeError("download blew up")

    def cancel(self, task_id):
        return False
