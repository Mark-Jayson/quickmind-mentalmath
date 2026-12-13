"""Sending email (password resets, email verification).

Works with either provider, picked by which API key is set:
  - RESEND_API_KEY  (https://resend.com): needs a domain you own
  - BREVO_API_KEY   (https://brevo.com): can send from a single verified address
plus MAIL_FROM, e.g.  QuickMind <hello@yourdomain.com>

Both are called over HTTPS, because Railway blocks outgoing SMTP on most plans.
With no key set, email features are switched off and the app hides them.
"""
import json
import logging
import os
import re
import urllib.error
import urllib.request

logger = logging.getLogger("uvicorn.error")


def _provider() -> str | None:
    if os.environ.get("RESEND_API_KEY"):
        return "resend"
    if os.environ.get("BREVO_API_KEY"):
        return "brevo"
    return None


def email_enabled() -> bool:
    return _provider() is not None and bool(os.environ.get("MAIL_FROM")) and bool(app_url())


def app_url() -> str | None:
    """Public address of the site, used in links inside emails.

    Taken from configuration (never from the request's Host header, which a
    visitor could fake to send people a link to another site).
    """
    url = os.environ.get("APP_URL")
    if not url and os.environ.get("RAILWAY_PUBLIC_DOMAIN"):
        url = f"https://{os.environ['RAILWAY_PUBLIC_DOMAIN']}"
    return url.rstrip("/") if url else None


def _parse_from(value: str) -> tuple[str | None, str]:
    match = re.match(r"^\s*(.*?)\s*<([^>]+)>\s*$", value)
    return (match.group(1) or None, match.group(2)) if match else (None, value.strip())


def send_email(to: str, subject: str, text: str, html: str) -> bool:
    """Send one email. Returns False (and logs) on failure instead of raising."""
    provider = _provider()
    sender = os.environ.get("MAIL_FROM", "")
    if not provider or not sender:
        logger.warning("Email not sent (no email provider configured): %s", subject)
        return False

    if provider == "resend":
        url = "https://api.resend.com/emails"
        headers = {"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"}
        payload = {"from": sender, "to": [to], "subject": subject, "text": text, "html": html}
    else:
        name, address = _parse_from(sender)
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {"api-key": os.environ["BREVO_API_KEY"]}
        payload = {
            "sender": {"email": address, **({"name": name} if name else {})},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": text,
            "htmlContent": html,
        }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return 200 <= response.status < 300
    except urllib.error.HTTPError as exc:
        body = exc.read()[:300].decode("utf-8", "replace")
        logger.error("Email provider %s rejected the message (%s): %s", provider, exc.code, body)
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.error("Could not reach email provider %s: %s", provider, exc)
    return False


def _html(paragraphs: list[str], link: str, button: str) -> str:
    body = "".join(f'<p style="margin:0 0 16px">{p}</p>' for p in paragraphs)
    return f"""<!doctype html><html><body style="margin:0;padding:24px;background:#f6f7f6;font-family:Arial,Helvetica,sans-serif;color:#1c1c1c">
<div style="max-width:480px;margin:0 auto;background:#fff;border-radius:12px;padding:28px">
<p style="margin:0 0 20px;font-weight:bold;letter-spacing:2px;color:#2f9e6e">QUICKMIND</p>
{body}
<p style="margin:24px 0"><a href="{link}" style="background:#1c1c1c;color:#fff;text-decoration:none;padding:12px 20px;border-radius:8px;display:inline-block">{button}</a></p>
<p style="margin:0;font-size:12px;color:#777">If the button doesn't work, copy this link into your browser:<br>{link}</p>
</div></body></html>"""


def send_password_reset(to: str, token: str) -> bool:
    link = f"{app_url()}/reset-password?token={token}"
    lines = [
        "Someone (hopefully you) asked to reset the password for your QuickMind account.",
        "This link works for 1 hour. If you didn't ask for this, you can ignore this email.",
    ]
    return send_email(to, "Reset your QuickMind password", "\n\n".join(lines + [link]), _html(lines, link, "Choose a new password"))


def send_verification(to: str, token: str, for_child: bool = False) -> bool:
    link = f"{app_url()}/verify-email?token={token}"
    if for_child:
        lines = [
            "A QuickMind account for your child was just created using this email address.",
            "QuickMind is a mental-math practice site. Children's accounts are hidden from public leaderboards by default.",
            "Please confirm this email address.",
        ]
        contact = os.environ.get("CONTACT_EMAIL")
        if contact:
            lines.append(f"If you didn't create this account, email {contact} and we'll delete it.")
    else:
        lines = ["Welcome to QuickMind! Please confirm your email address so you can reset your password if you ever forget it."]
    return send_email(to, "Confirm your email for QuickMind", "\n\n".join(lines + [link]), _html(lines, link, "Confirm email"))
