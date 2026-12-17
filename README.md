# shelfmark-test-providers

Providers for testing [Shelfmark](https://github.com/calibrain/shelfmark)'s provider support: one that works, and one for each way a provider can go wrong. Each top-level folder is one provider. They need a Shelfmark build with provider support ([naxhh/shelfmark#3](https://github.com/naxhh/shelfmark/pull/3) and [#4](https://github.com/naxhh/shelfmark/pull/4), not in a release yet).

> A provider is code that runs inside Shelfmark with its permissions. These do nothing harmful, but the failing ones crash on purpose. Use a throwaway instance.

## Using them

Copy the folders you want into Shelfmark's `/config/providers/`, restart, then turn them on in Settings > Providers (or list their ids in `/config/providers/.state.json`). Providers are off until turned on, and a restart applies the change. The invalid ones show up in the list but cannot be turned on.

## What each one does

### Works

| Folder | What |
|---|---|
| `demo` | A release source with a settings tab: an enable checkbox, the text of the book, a text style (as written, UPPERCASE, lowercase), a number of results per search and a "Show the text" button. A search returns that many canned releases. Downloading one makes a small valid **EPUB** whose only chapter is the configured text, which then goes through the normal pipeline into your books folder. |
| `demo_metadata` | A metadata provider with five made-up books (search `demo` to list four, or an author such as `Ada`), a settings tab with an enable checkbox and a result limit. Pick it as the metadata provider, search, and use `demo` on a result to chain the two. |

### Fails to load (state **Failed to load**)

| Folder | What happens |
|---|---|
| `fail_import` | Registers a source, then raises on import. The source must not exist afterwards. |
| `fail_collision` | Tries to register `direct_download`. It is rejected and the built-in stays. |

### Invalid (state **Invalid**, cannot be turned on, never imported)

| Folder | Why |
|---|---|
| `fail_id_mismatch` | The manifest `id` is not the folder name. |
| `fail_bad_id` | The `id` has capitals and spaces. |
| `fail_bad_json` | `provider.json` is not valid JSON. |
| `fail_future_api` | `api_version` is 99, newer than Shelfmark. |
| `fail_bad_provides` | `provides` lists something Shelfmark does not know. |

### Loads, then fails when used

| Folder | What happens |
|---|---|
| `fail_search` | Search raises an unexpected `KeyError`. The search shows a failure for this source only. |
| `fail_unavailable` | Search raises `SourceUnavailableError`, whose message ("The test service is down (this is expected)") is shown to the user. |
| `fail_is_available` | `is_available()` raises, so the source is left out of the source list, and the list still works. |
| `fail_download` | Search returns a release; downloading it raises, so the queue shows a failed download. |
| `fail_no_handler` | A source with no download handler: it searches, a download cannot start. Logged as a warning at startup. |
| `fail_metadata_search` | A metadata provider whose search raises an unexpected `KeyError`. The loader only isolates release sources, so this shows what the app does with it today. |

## Tests

They load every folder through Shelfmark's loader and check each case above. They import Shelfmark, so run them from a Shelfmark checkout with provider support:

```sh
cd /path/to/shelfmark
PYTHONPATH=. uv run pytest -p no:cacheprovider --rootdir /path/to/shelfmark-test-providers \
  -c pyproject.toml /path/to/shelfmark-test-providers/tests
```
