"""Write the static error pages nginx shows itself, e.g. when the app is down (502)
or a client sends too much (413). Their HTML is the same as the app's own error
pages, so visitors see the same friendly page whether the app answered or not.

    python manage.py export_error_pages ../nginx/error-pages

The output is committed in nginx/error-pages/ and baked into the nginx image by
nginx/Dockerfile. Re-run this whenever error_page/errors.py or the template changes.
"""
from pathlib import Path

from django.core.management.base import BaseCommand

from error_page.errors import render_error

# The statuses nginx can produce on its own (the app renders the rest itself).
NGINX_CODES = (400, 408, 413, 429, 500, 502, 503, 504)


def page_html(code):
    return render_error(code).content.decode()


class Command(BaseCommand):
    help = "Export the static error pages for nginx."

    def add_arguments(self, parser):
        parser.add_argument("out_dir")

    def handle(self, out_dir, **options):
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for code in NGINX_CODES:
            (out / f"{code}.html").write_text(page_html(code), encoding="utf-8", newline="\n")
        self.stdout.write(f"Wrote {len(NGINX_CODES)} error pages to {out}")
