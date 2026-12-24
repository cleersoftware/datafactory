"""Send email with one function. Pick a backend with MAIL_BACKEND:

    console  print emails to the terminal (default in development)
    smtp     any SMTP server (MAIL_SERVER, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD)
    resend   resend.com (RESEND_API_KEY)
    memory   keep them in `outbox` (used by tests)

    send_email("ann@example.com", "Welcome", template="emails/welcome.html", name="Ann")
"""
import json
import smtplib
import ssl
import threading
import urllib.request
from email.message import EmailMessage

from flask import current_app, render_template

outbox = []


def send_email(to, subject, template=None, html=None, text=None, background=True, **context):
    if template:
        html = render_template(template, **context)
    recipients = [to] if isinstance(to, str) else list(to)
    config = current_app.config
    message = {
        "from": config["MAIL_FROM"],
        "to": recipients,
        "subject": subject,
        "html": html or "",
        "text": text or "",
    }
    backend = config["MAIL_BACKEND"]
    sender = {"console": _console, "smtp": _smtp, "resend": _resend, "memory": _memory}.get(backend)
    if sender is None:
        raise RuntimeError(f"Unknown MAIL_BACKEND {backend!r}")

    settings = {k: v for k, v in config.items() if k.startswith(("MAIL_", "RESEND_"))}
    logger = current_app.logger

    def deliver():
        try:
            sender(message, settings)
        except Exception:
            logger.exception("Sending email to %s failed", recipients)

    if background and backend in ("smtp", "resend"):
        threading.Thread(target=deliver, daemon=True).start()
    else:
        deliver()
    return True


def _memory(message, settings):
    outbox.append(message)


def _console(message, settings):
    print(
        "\n----- email -----\n"
        f"To: {', '.join(message['to'])}\nSubject: {message['subject']}\n\n"
        f"{message['text'] or message['html']}\n"
        "-----------------\n",
        flush=True,
    )


def _smtp(message, settings):
    email = EmailMessage()
    email["From"] = message["from"]
    email["To"] = ", ".join(message["to"])
    email["Subject"] = message["subject"]
    email.set_content(message["text"] or "This email needs an HTML-capable client.")
    if message["html"]:
        email.add_alternative(message["html"], subtype="html")

    host, port = settings["MAIL_SERVER"], settings["MAIL_PORT"]
    context = ssl.create_default_context()
    if settings["MAIL_USE_SSL"]:
        server = smtplib.SMTP_SSL(host, port, context=context, timeout=20)
    else:
        server = smtplib.SMTP(host, port, timeout=20)
        if settings["MAIL_USE_TLS"]:
            server.starttls(context=context)
    with server:
        if settings.get("MAIL_USERNAME"):
            server.login(settings["MAIL_USERNAME"], settings["MAIL_PASSWORD"] or "")
        server.send_message(email)


def _resend(message, settings):
    key = settings.get("RESEND_API_KEY")
    if not key:
        raise RuntimeError("RESEND_API_KEY is not set")
    payload = {k: v for k, v in message.items() if v}
    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        if response.status >= 300:
            raise RuntimeError(f"Resend answered {response.status}")
