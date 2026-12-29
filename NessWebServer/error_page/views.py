"""Error-page views. The real logic lives in error_page.errors; these names are
kept so existing references (and Django's handler lookups) keep working."""
from error_page.errors import (  # noqa: F401
    bad_request,
    csrf_failure,
    page_not_found,
    permission_denied,
    preview,
    render_error,
    server_error,
)

# Backwards-compatible aliases for the old handler names.
handler404 = page_not_found
handler500 = server_error
