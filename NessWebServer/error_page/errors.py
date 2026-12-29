"""Friendly, on-brand error pages for every HTTP status a visitor can run into.

All codes share one self-contained template (inline CSS and artwork, no CDN or
static files), so the page still renders when the app is half broken, and the
same HTML can be exported for nginx to show when the app is not reachable at all
(see the export_error_pages management command).

The handlers render without a request context on purpose: a 500 must not depend
on context processors, the database or the session, any of which may be what
failed.
"""
import logging

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent
from django.http import HttpResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

# mood: the face on the keypad. o = surprised, sad, flat, sleepy, dizzy.
# retry: offer a "Try again" button (the problem is likely to pass).
# armed: remind people that a real alarm is still watching the house.
ERRORS = {
    400: dict(title="Bad request", headline="That signal came through garbled",
              text="Something in what your browser sent did not make sense to us. Go back, reload the page and try again.",
              quip="Must be interference on the line.", mood="dizzy"),
    401: dict(title="Sign in needed", headline="Disarm first",
              text="You need to sign in before you can open this page.",
              quip="No code, no entry.", mood="flat", signin=True),
    403: dict(title="Not allowed", headline="This zone is off-limits",
              text="You do not have access to this page or action. If you think you should, ask your administrator.",
              quip="The panel does not recognise you. Nothing personal.", mood="flat"),
    404: dict(title="Not found", headline="No sensor on this door",
              text="We could not find that page. It may have been moved, renamed or never existed.",
              quip="We swept every zone. Twice.", mood="o"),
    405: dict(title="Method not allowed", headline="Wrong code for this keypad",
              text="This page cannot be used that way. Go back and use the buttons on the page.",
              quip="Right idea, wrong button.", mood="dizzy"),
    408: dict(title="Request timeout", headline="We waited for the all-clear…",
              text="Your browser took too long to send the request. Check your connection and try again.",
              quip="The line went quiet.", mood="sleepy", retry=True),
    413: dict(title="Too large", headline="That will not fit down the wire",
              text="What you sent is larger than we accept. Try a smaller file or less text.",
              quip="We guard homes, not warehouses.", mood="o"),
    429: dict(title="Too many requests", headline="Easy on the keypad",
              text="That was a lot of requests in a short time. Take a breather and try again in a minute.",
              quip="Even the alarm needs a moment between beeps.", mood="dizzy", retry=True),
    500: dict(title="Server error", headline="We tripped our own alarm",
              text="Something went wrong on our side. We have been told about it and are on it. Please try again in a moment.",
              quip="Someone opened the wrong panel.", mood="sad", retry=True, armed=True),
    502: dict(title="Bad gateway", headline="The panel is not answering",
              text="Our app is not responding right now, most likely because it is restarting. Please try again in a minute.",
              quip="Have you tried arming it off and on again? We are.", mood="sleepy", retry=True, armed=True),
    503: dict(title="Service unavailable", headline="Back on watch shortly",
              text="We are doing some maintenance or are very busy right now. Please try again in a few minutes.",
              quip="Just testing the siren.", mood="sleepy", retry=True, armed=True),
    504: dict(title="Gateway timeout", headline="No answer from the control room",
              text="Our app did not answer in time. Please try again in a moment.",
              quip="Somewhere, a status light is still blinking.", mood="sad", retry=True, armed=True),
}

VARIANTS = {
    "csrf": dict(code=403, title="Page expired", headline="This session timed out",
                 text="The form was open for a long time, or your browser blocked our cookie, so we could not "
                      "accept it. Reload the page and try again.",
                 quip="Your session went to sleep. Wake it with a reload.", mood="sleepy", retry=True),
}


def error_context(code, variant=None, message=None):
    info = dict(ERRORS.get(code) or ERRORS[500 if code >= 500 else 400])
    if variant:
        info.update(VARIANTS[variant])
    info.update(code=info.get("code", code), brand_name=getattr(settings, "BRAND_NAME", "Ness"))
    if message:
        info["text"] = message
    return info


def render_error(code, variant=None, message=None, status=None):
    """The error page as an HttpResponse. Never raises: falls back to plain text."""
    ctx = error_context(code, variant, message)
    try:
        html = render_to_string("error_page/page.html", ctx)
    except Exception:  # noqa: BLE001 - the error page itself must not fail
        logger.exception("Could not render the %s error page", code)
        html = f"<!DOCTYPE html><title>{ctx['title']}</title><h1>{ctx['headline']}</h1><p>{ctx['text']}</p>"
    return HttpResponse(html, status=status or ctx["code"])


# --- Django handlers (wired up in NessWebServer/urls.py and settings) -----------

def bad_request(request, exception=None):
    if isinstance(exception, (RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent)):
        return render_error(413)
    return render_error(400)


def permission_denied(request, exception=None):
    reason = str(exception or "").strip()  # our own PermissionDenied messages are written for users
    if reason:
        return render_error(403, message=f"{reason} If you think you should have access, ask your administrator.")
    return render_error(403)


def page_not_found(request, exception=None):
    return render_error(404)


def server_error(request):
    return render_error(500)


def csrf_failure(request, reason=""):
    login_path = getattr(settings, "LOGIN_URL", "/accounts/login/")
    if request.path == login_path:
        # Signing in changes the token, so this is a sign-in page left open in a tab or restored by
        # the browser. Send whoever is already signed in home, and anyone else to a fresh form.
        if not request.user.is_authenticated:
            messages.warning(request, "That sign-in page was out of date. Please sign in again.")
        return redirect("/")
    return render_error(403, variant="csrf")


def preview(request):
    """Superusers (or anyone in DEBUG) can look at every error page: /error-preview/ lists them."""
    from django.http import Http404
    if not (settings.DEBUG or (request.user.is_authenticated and request.user.is_superuser)):
        raise Http404
    key = request.GET.get("page", "")
    if not key:
        pages = [(str(code), info["headline"]) for code, info in ERRORS.items()]
        pages += [(key, info["headline"]) for key, info in VARIANTS.items()]
        links = "".join(f'<li><a href="/error-preview/?page={key}">{key}</a> {headline}</li>' for key, headline in pages)
        return HttpResponse(f"<!DOCTYPE html><title>Error pages</title><h1>Error pages</h1><ul>{links}</ul>")
    if key in VARIANTS:
        return render_error(VARIANTS[key]["code"], variant=key)
    if key.isdigit() and int(key) in ERRORS:
        return render_error(int(key))
    raise Http404


class ErrorPageMiddleware:
    """Gives a page to empty error responses a browser would otherwise show blank.

    Django answers a wrong HTTP method (405, e.g. opening a POST-only URL) with an
    empty body. Only HTML-accepting requests are touched, so the JSON API and the
    service worker keep their plain responses.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (response.status_code in ERRORS and not getattr(response, "streaming", False)
                and not response.content
                and "text/html" in request.headers.get("Accept", "")
                and not request.path.startswith("/api/")):
            page = render_error(response.status_code)
            for header in ("Allow", "Retry-After"):
                if response.has_header(header):
                    page[header] = response[header]
            return page
        return response
