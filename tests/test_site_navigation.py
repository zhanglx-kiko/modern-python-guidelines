"""Check a nested route against the actual configured project prefix."""

import pytest

from tools.check_site import Page, _check_page


def test_favicon_is_unique_and_stays_under_the_site_base() -> None:
    for base in ("/", "/nested/guide/"):
        route = base + "adoption/ai"
        html = (
            '<meta name="handbook-version" content="1.2.3">'
            f'<link rel="stylesheet" href="{base}style.css">'
            f'<script src="{base}app.js"></script>'
        )
        image = base + "favicon.svg"
        icon = f'<link rel="icon" href="{image}">'
        assets = {base + "style.css", base + "app.js", image}
        _check_page(Page(html + icon), route, base, "1.2.3", assets)
        for broken in (
            "",
            icon * 2,
            icon + icon.replace("icon", "shortcut ICON", 1),
            icon.replace(image, "favicon.svg"),
            icon.replace(image, "/favicon.ico"),
            icon.replace(image, "https://invalid.example/favicon.svg"),
        ):
            with pytest.raises(ValueError, match="favicon"):
                _check_page(Page(html + broken), route, base, "1.2.3", assets)
        with pytest.raises(ValueError, match="favicon"):
            _check_page(Page(html + icon), route, base, "1.2.3", assets - {image})
