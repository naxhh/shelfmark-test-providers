"""Demo metadata provider: a small canned catalogue, with a configurable number of results."""

from shelfmark.plugin_api import (
    BookMetadata,
    CheckboxField,
    HeadingField,
    MetadataProvider,
    MetadataSearchOptions,
    NumberField,
    SettingsField,
    config,
    register_provider,
    register_settings,
)

CATALOGUE = [
    ("1", "Demo Book One", "Ada Example", "9780000000011", 2001),
    ("2", "Demo Book Two", "Ada Example", "9780000000028", 2005),
    ("3", "The Demo Atlas", "Bruno Sample", "9780000000035", 2010),
    ("4", "A Test of Patience", "Bruno Sample", "9780000000042", 2015),
    ("5", "Notes on Demos", "Chen Placeholder", "9780000000059", 2020),
]


def _book(entry: tuple[str, str, str, str, int]) -> BookMetadata:
    book_id, title, author, isbn, year = entry
    return BookMetadata(
        provider="demo_meta",
        provider_id=book_id,
        provider_display_name="Demo metadata",
        title=title,
        authors=[author],
        isbn_13=isbn,
        publish_year=year,
        language="en",
        description=f"{title} is a made-up book from the demo metadata provider.",
    )


@register_settings("demo_meta_config", "Demo metadata", icon="book", order=49)
def demo_meta_settings() -> list[SettingsField]:
    return [
        HeadingField(
            key="demo_meta_heading",
            title="Demo metadata",
            description="A test metadata provider with five made-up books.",
        ),
        CheckboxField(
            key="DEMO_META_ENABLED",
            label="Enable the demo metadata provider",
            default=False,
        ),
        NumberField(
            key="DEMO_META_RESULTS",
            label="Most results per search",
            default=5,
            min_value=1,
            max_value=5,
            show_when={"field": "DEMO_META_ENABLED", "value": True},
        ),
    ]


@register_provider("demo_meta")
class DemoMetadataProvider(MetadataProvider):
    name = "demo_meta"
    display_name = "Demo metadata"
    requires_auth = False

    def is_available(self) -> bool:
        return True

    def search(self, options: MetadataSearchOptions) -> list[BookMetadata]:
        words = options.query.lower().split()
        limit = min(options.limit, int(config.get("DEMO_META_RESULTS", 5)))
        found = [
            entry
            for entry in CATALOGUE
            if any(word in f"{entry[1]} {entry[2]}".lower() for word in words)
        ]
        return [_book(entry) for entry in found][:limit]

    def get_book(self, book_id: str) -> BookMetadata | None:
        return next((_book(entry) for entry in CATALOGUE if entry[0] == book_id), None)

    def search_by_isbn(self, isbn: str) -> BookMetadata | None:
        return next((_book(entry) for entry in CATALOGUE if entry[3] == isbn), None)
