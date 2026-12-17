"""Search reports an expected failure with a message for the user."""

from shelfmark.plugin_api import (
    DownloadHandler,
    ReleaseSource,
    SourceUnavailableError,
    register_handler,
    register_source,
)


@register_source("fail_unavailable")
class Source(ReleaseSource):
    name = "fail_unavailable"
    display_name = "Fail unavailable"

    def is_available(self) -> bool:
        return True

    def search(self, book, plan, *, expand_search=False, content_type="ebook"):
        raise SourceUnavailableError("The test service is down (this is expected)")


@register_handler("fail_unavailable")
class Handler(DownloadHandler):
    def download(self, task, cancel_flag, progress_callback, status_callback):
        return None

    def cancel(self, task_id):
        return False
