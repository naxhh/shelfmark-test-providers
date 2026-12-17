"""A metadata provider whose search raises an error nobody planned for."""

from shelfmark.plugin_api import (
    BookMetadata,
    CheckboxField,
    MetadataProvider,
    MetadataSearchOptions,
    SettingsField,
    register_provider,
    register_settings,
)


@register_settings("fail_meta_config", "Fail metadata search", icon="book", order=49)
def fail_meta_settings() -> list[SettingsField]:
    return [
        CheckboxField(
            key="FAIL_META_ENABLED",
            label="Enable the failing metadata provider",
            default=False,
        ),
    ]


@register_provider("fail_meta")
class FailingMetadataProvider(MetadataProvider):
    name = "fail_meta"
    display_name = "Fail metadata search"
    requires_auth = False

    def is_available(self) -> bool:
        return True

    def search(self, options: MetadataSearchOptions) -> list[BookMetadata]:
        raise KeyError("metadata search blew up")

    def get_book(self, book_id: str) -> BookMetadata | None:
        return None

    def search_by_isbn(self, isbn: str) -> BookMetadata | None:
        return None
