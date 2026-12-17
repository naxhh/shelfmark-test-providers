"""Every test provider, loaded through Shelfmark's loader, behaves as its README says."""

import json
import shutil
import sys
import threading
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from shelfmark import metadata_providers, release_sources
from shelfmark.core import release_search
from shelfmark.core.config import config
from shelfmark.core.models import DownloadTask
from shelfmark.metadata_providers import BookMetadata, MetadataSearchOptions
from shelfmark.providers import ProviderState, get_statuses, load_providers

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = sorted(p.name for p in ROOT.iterdir() if (p / "provider.json").is_file())


@pytest.fixture
def loaded(tmp_path: Path) -> dict[str, Any]:
    folder = tmp_path / "providers"
    folder.mkdir()
    for name in PROVIDERS:
        shutil.copytree(ROOT / name, folder / name)
    (folder / ".state.json").write_text(json.dumps({"enabled": PROVIDERS}))
    load_providers(folder)
    return {status.id: status for status in get_statuses()}


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    values: dict[str, Any] = {"DEMO_BOOK_ENABLED": True}
    real_get = config.get
    monkeypatch.setattr(
        config, "get", lambda key, default=None: values.get(key, real_get(key, default))
    )
    return values


def _book() -> BookMetadata:
    return BookMetadata(provider="x", provider_id="1", title="Dune", authors=["Frank Herbert"])


def _task(source: str) -> DownloadTask:
    return DownloadTask(task_id=f"{source}:1", source=source, title="Dune", format="epub")


def _search(source: str):
    return release_search.search_source_releases(source, _book(), include_error_detail=False)


def test_every_folder_is_a_test_provider():
    assert "demo" in PROVIDERS
    assert len(PROVIDERS) == 15


@pytest.mark.parametrize(
    ("provider", "state"),
    [
        ("demo", ProviderState.LOADED),
        ("fail_search", ProviderState.LOADED),
        ("fail_unavailable", ProviderState.LOADED),
        ("fail_is_available", ProviderState.LOADED),
        ("fail_download", ProviderState.LOADED),
        ("fail_no_handler", ProviderState.LOADED),
        ("demo_metadata", ProviderState.LOADED),
        ("fail_metadata_search", ProviderState.LOADED),
        ("fail_import", ProviderState.FAILED),
        ("fail_collision", ProviderState.FAILED),
        ("fail_id_mismatch", ProviderState.INVALID),
        ("fail_bad_id", ProviderState.INVALID),
        ("fail_bad_json", ProviderState.INVALID),
        ("fail_future_api", ProviderState.INVALID),
        ("fail_bad_provides", ProviderState.INVALID),
    ],
)
def test_each_provider_ends_in_its_state(loaded, provider, state):
    assert loaded[provider].state is state


def test_fail_import_leaves_nothing_registered(loaded):
    assert "crash on import" in (loaded["fail_import"].error or "")
    assert "fail_import" not in release_sources._SOURCES


def test_fail_collision_keeps_the_builtin(loaded):
    assert "tried to replace" in (loaded["fail_collision"].error or "")
    assert release_sources._SOURCES["direct_download"].display_name != "Not the real one"


@pytest.mark.parametrize(
    ("provider", "message"),
    [
        ("fail_id_mismatch", "must equal the folder name"),
        ("fail_bad_id", "'id' must be"),
        ("fail_bad_json", "not valid JSON"),
        ("fail_future_api", "needs plugin API"),
        ("fail_bad_provides", "'provides'"),
    ],
)
def test_invalid_providers_say_why_and_are_never_imported(loaded, provider, message):
    assert message in (loaded[provider].error or "")
    assert not any(name.startswith(f"shelfmark_providers.{provider}") for name in sys.modules)


def test_unexpected_search_error_is_a_failed_search(loaded):
    source, releases, message = _search("fail_search")

    assert source is None
    assert releases == []
    assert message == "fail_search: search failed"


def test_expected_search_error_shows_its_message(loaded):
    _, _, message = _search("fail_unavailable")

    assert message is not None
    assert "The test service is down" in message


def test_is_available_error_hides_the_source_but_not_the_list(loaded):
    names = [s["name"] for s in release_sources.list_available_sources()]

    assert "fail_is_available" not in names
    assert "direct_download" in names


def test_download_error_propagates_from_the_handler(loaded):
    handler = release_sources.get_handler("fail_download")

    with pytest.raises(RuntimeError, match="download blew up"):
        handler.download(_task("fail_download"), threading.Event(), MagicMock(), MagicMock())


def test_source_without_handler_cannot_download(loaded):
    assert release_sources.get_source("fail_no_handler") is not None
    with pytest.raises(ValueError, match="fail_no_handler"):
        release_sources.get_handler("fail_no_handler")


def test_demo_registers_its_settings_tab(loaded):
    assert loaded["demo"].settings_tabs == ["demo_book_config"]
    assert loaded["demo"].release_sources == ["demo_book"]


def test_demo_is_available_only_when_enabled(loaded, settings):
    source = release_sources.get_source("demo_book")
    assert source.is_available()

    settings["DEMO_BOOK_ENABLED"] = False
    assert not source.is_available()


@pytest.mark.parametrize("count", [1, 3, 7])
def test_demo_returns_as_many_results_as_configured(loaded, settings, count):
    settings["DEMO_BOOK_RESULTS"] = count
    source = release_sources.get_source("demo_book")
    plan = MagicMock(manual_query="Dune", primary_query="Dune")

    releases = source.search(_book(), plan)

    assert len(releases) == count
    assert {r.format for r in releases} == {"epub"}


def _chapter_text(path: str) -> str:
    with zipfile.ZipFile(path) as epub:
        assert epub.namelist()[0] == "mimetype"
        assert epub.read("mimetype") == b"application/epub+zip"
        return epub.read("chapter.xhtml").decode()


@pytest.mark.parametrize(
    ("style", "expected"),
    [("as_is", "Hello World"), ("upper", "HELLO WORLD"), ("lower", "hello world")],
)
def test_demo_download_is_an_epub_with_the_configured_text(
    loaded, settings, tmp_path, style, expected
):
    settings.update(DEMO_BOOK_TEXT="Hello World", DEMO_BOOK_STYLE=style)
    sys.modules["shelfmark_providers.demo"].TMP_DIR = tmp_path / "tmp"
    (tmp_path / "tmp").mkdir()
    progress = MagicMock()

    path = release_sources.get_handler("demo_book").download(
        _task("demo_book"), threading.Event(), progress, MagicMock()
    )

    assert path is not None
    assert Path(path).suffix == ".epub"
    assert f"<p>{expected}</p>" in _chapter_text(path)
    progress.assert_called_with(100.0)


def test_demo_text_is_escaped(loaded, settings, tmp_path):
    settings["DEMO_BOOK_TEXT"] = "<b>bold</b> & more"
    sys.modules["shelfmark_providers.demo"].TMP_DIR = tmp_path / "tmp"
    (tmp_path / "tmp").mkdir()

    path = release_sources.get_handler("demo_book").download(
        _task("demo_book"), threading.Event(), MagicMock(), MagicMock()
    )

    assert "&lt;b&gt;bold&lt;/b&gt; &amp; more" in _chapter_text(path)


def test_demo_download_honours_cancel(loaded, settings, tmp_path):
    sys.modules["shelfmark_providers.demo"].TMP_DIR = tmp_path / "tmp"
    (tmp_path / "tmp").mkdir()
    cancel = threading.Event()
    cancel.set()

    result = release_sources.get_handler("demo_book").download(
        _task("demo_book"), cancel, MagicMock(), MagicMock()
    )

    assert result is None
    assert list((tmp_path / "tmp").iterdir()) == []


def test_demo_metadata_registers_its_provider_and_tab(loaded):
    assert loaded["demo_metadata"].metadata_providers == ["demo_meta"]
    assert loaded["demo_metadata"].settings_tabs == ["demo_meta_config"]
    assert metadata_providers.is_provider_registered("demo_meta")


def test_demo_metadata_searches_its_catalogue(loaded, settings):
    provider = metadata_providers.get_provider("demo_meta")

    assert len(provider.search(MetadataSearchOptions(query="demo"))) == 4
    assert [b.title for b in provider.search(MetadataSearchOptions(query="atlas"))] == [
        "The Demo Atlas"
    ]
    assert provider.search(MetadataSearchOptions(query="zzz")) == []


def test_demo_metadata_limit_follows_the_setting(loaded, settings):
    settings["DEMO_META_RESULTS"] = 2
    provider = metadata_providers.get_provider("demo_meta")

    assert len(provider.search(MetadataSearchOptions(query="demo"))) == 2


def test_demo_metadata_finds_books_by_id_and_isbn(loaded):
    provider = metadata_providers.get_provider("demo_meta")

    assert provider.get_book("3").title == "The Demo Atlas"
    assert provider.search_by_isbn("9780000000042").title == "A Test of Patience"
    assert provider.get_book("99") is None


def test_failing_metadata_search_is_not_isolated_by_the_loader(loaded):
    provider = metadata_providers.get_provider("fail_meta")

    with pytest.raises(KeyError, match="metadata search blew up"):
        provider.search(MetadataSearchOptions(query="dune"))
