"""Search raises an error the source did not plan for."""

from shelfmark.plugin_api import (
    DownloadHandler,
    ReleaseSource,
    register_handler,
    register_source,
)


@register_source("fail_search")
class Source(ReleaseSource):
    name = "fail_search"
    display_name = "Fail search"

    def is_available(self) -> bool:
        return True

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        raise KeyError("search blew up")


@register_handler("fail_search")
class Handler(DownloadHandler):
    def download(self, task, cancel_flag, progress_callback, status_callback):
        return None

    def cancel(self, task_id):
        return False
