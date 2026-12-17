"""is_available raises, which runs every time the sources are listed."""

from shelfmark.plugin_api import (
    DownloadHandler,
    ReleaseSource,
    register_handler,
    register_source,
)


@register_source("fail_is_available")
class Source(ReleaseSource):
    name = "fail_is_available"
    display_name = "Fail is_available"

    def is_available(self) -> bool:
        raise RuntimeError("is_available blew up")

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        return []


@register_handler("fail_is_available")
class Handler(DownloadHandler):
    def download(self, task, cancel_flag, progress_callback, status_callback):
        return None

    def cancel(self, task_id):
        return False
