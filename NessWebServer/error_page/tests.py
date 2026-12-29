from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from error_page.errors import ERRORS, VARIANTS, render_error
from error_page.management.commands.export_error_pages import NGINX_CODES, page_html

# The committed static pages live at <repo root>/nginx/error-pages (BASE_DIR is the
# inner NessWebServer/ directory; its parent is the repo root).
EXPORT_DIR = Path(settings.BASE_DIR).parent / "nginx" / "error-pages"


class ErrorPageRenderTests(SimpleTestCase):
    def test_every_error_renders(self):
        for code in ERRORS:
            with self.subTest(code=code):
                response = render_error(code)
                self.assertEqual(response.status_code, code)
                self.assertIn(b"</html>", response.content)

    def test_variants_render(self):
        for name in VARIANTS:
            with self.subTest(variant=name):
                response = render_error(VARIANTS[name]["code"], variant=name)
                self.assertIn(b"</html>", response.content)


class ExportedPagesFreshTests(SimpleTestCase):
    """The committed nginx pages must match the current template, so a template
    change that is not re-exported is caught here rather than on the server."""

    def test_exported_pages_are_up_to_date(self):
        for code in NGINX_CODES:
            with self.subTest(code=code):
                path = EXPORT_DIR / f"{code}.html"
                self.assertTrue(path.exists(), f"Missing {path}. Run: manage.py export_error_pages ../nginx/error-pages")
                # Compare newline-agnostically: git may check the files out with CRLF
                # on some platforms, while the exporter writes LF.
                current = page_html(code).replace("\r\n", "\n")
                committed = path.read_text(encoding="utf-8").replace("\r\n", "\n")
                self.assertEqual(
                    committed, current,
                    f"{path} is stale. Re-run: manage.py export_error_pages ../nginx/error-pages",
                )
