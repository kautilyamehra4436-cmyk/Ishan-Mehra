"""Safe public-web acquisition with provenance and Gate 6 handoff.

This module fetches bounded text documents only. It does not execute page code,
download PDFs, authenticate publishers, or treat fetched text as verified facts.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.message import Message
from html.parser import HTMLParser
from typing import Any

REDIRECT_CODES = {301, 302, 303, 307, 308}
TEXT_TYPES = {
    "text/html", "text/plain", "text/xml", "application/xml",
    "application/json", "application/xhtml+xml",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "title":
            self._in_title = True
        if tag in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        if tag in {"script", "style", "noscript", "svg"} and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if not self._skip_depth and data.strip():
            self.text_parts.append(data.strip())


class PublicSourceAcquirer:
    """Fetch allowlisted, globally-routable public hosts with strict limits."""

    def __init__(
        self, *, allowed_hosts: set[str] | None = None,
        timeout: float = 10.0, max_bytes: int = 1_000_000,
        max_redirects: int = 4, allow_http: bool = False,
        user_agent: str = "IshanMehraResearchBot/0.1 (public research; contact: owner)",
    ):
        if not 1 <= timeout <= 30:
            raise ValueError("timeout must be between 1 and 30 seconds")
        if not 1024 <= max_bytes <= 5_000_000:
            raise ValueError("max_bytes must be between 1024 and 5,000,000")
        if not 0 <= max_redirects <= 8:
            raise ValueError("max_redirects must be between 0 and 8")
        hosts = set()
        for host in allowed_hosts or set():
            if not isinstance(host, str) or not host.strip():
                raise ValueError("allowed_hosts must contain hostnames")
            normalized = host.strip().lower().rstrip(".")
            if "/" in normalized or ":" in normalized or "@" in normalized:
                raise ValueError("allowed_hosts entries must be plain hostnames")
            hosts.add(normalized)
        self.allowed_hosts = hosts
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.allow_http = allow_http
        self.user_agent = user_agent[:200]
        self._opener = urllib.request.build_opener(_NoRedirect())

    def _validate_url(self, url: str) -> urllib.parse.SplitResult:
        if not isinstance(url, str) or len(url) > 4096:
            raise ValueError("URL must be a string no longer than 4096 characters")
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.lower() not in ({"https", "http"} if self.allow_http else {"https"}):
            raise ValueError("only HTTPS URLs are allowed by default")
        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("URL must have a hostname and no embedded credentials")
        if parsed.fragment:
            url = urllib.parse.urlunsplit(parsed._replace(fragment=""))
            parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname.lower().rstrip(".")
        if host not in self.allowed_hosts:
            raise ValueError(f"host is not in allowed_hosts: {host}")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("invalid URL port") from exc
        expected = 443 if parsed.scheme.lower() == "https" else 80
        if port not in (None, expected):
            raise ValueError("only standard HTTPS/HTTP ports are allowed")
        if not parsed.path:
            parsed = parsed._replace(path="/")
        return parsed

    def _resolve_public(self, host: str, port: int) -> None:
        try:
            records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ValueError(f"DNS resolution failed for {host}") from exc
        if not records:
            raise ValueError(f"no DNS addresses for {host}")
        addresses = {record[4][0].split("%", 1)[0] for record in records}
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if not ip.is_global:
                raise ValueError(f"non-public destination blocked: {address}")

    def _request_once(self, url: str):
        request = urllib.request.Request(
            url, headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,text/plain,application/json,application/xml,text/xml;q=0.9",
                "Accept-Encoding": "identity",
                "Connection": "close",
            }, method="GET",
        )
        try:
            response = self._opener.open(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, b""
        with response:
            status = response.status
            headers = response.headers
            declared = headers.get("Content-Length")
            if declared:
                try:
                    if int(declared) > self.max_bytes:
                        raise ValueError("response exceeds max_bytes")
                except ValueError as exc:
                    if str(exc) == "response exceeds max_bytes":
                        raise
                    raise ValueError("invalid Content-Length header") from exc
            body = response.read(self.max_bytes + 1)
            if len(body) > self.max_bytes:
                raise ValueError("response exceeds max_bytes")
            return status, headers, body

    def fetch(self, url: str) -> dict[str, Any]:
        current = url
        redirects = 0
        while True:
            parsed = self._validate_url(current)
            host = parsed.hostname.lower().rstrip(".")
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            self._resolve_public(host, port)
            normalized = urllib.parse.urlunsplit(parsed)
            status, headers, body = self._request_once(normalized)
            if status in REDIRECT_CODES:
                location = headers.get("Location")
                if not location or redirects >= self.max_redirects:
                    raise ValueError("redirect missing Location or redirect limit reached")
                current = urllib.parse.urljoin(normalized, location)
                redirects += 1
                continue
            if status < 200 or status >= 300:
                raise ValueError(f"source returned HTTP status {status}")
            content_type = headers.get_content_type().lower()
            if content_type not in TEXT_TYPES:
                raise ValueError(f"unsupported content type: {content_type}")
            if not body:
                raise ValueError("source returned an empty body")
            message = Message()
            message["content-type"] = headers.get("Content-Type", "text/plain")
            charset = message.get_content_charset() or "utf-8"
            try:
                decoded = body.decode(charset, errors="replace")
            except LookupError:
                decoded = body.decode("utf-8", errors="replace")
            title = host
            if content_type in {"text/html", "application/xhtml+xml"}:
                parser = _PageText()
                parser.feed(decoded)
                title = " ".join(" ".join(parser.title_parts).split())[:500] or host
                text = "\n".join(parser.text_parts)
            else:
                text = decoded
            text = text.strip()
            if not text:
                raise ValueError("no readable text found in source")
            if len(text) > self.max_bytes:
                raise ValueError("extracted text exceeds max_bytes")
            fetched_at = _now()
            return {
                "title": title,
                "requested_url": url,
                "final_url": normalized,
                "host": host,
                "http_status": status,
                "content_type": content_type,
                "fetched_at": fetched_at,
                "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "content": text,
                "redirect_count": redirects,
                "verification_status": "UNVERIFIED_SOURCE_CONTENT",
                "limitations": [
                    "HTTP success and TLS do not prove publisher identity or factual accuracy.",
                    "Page text is untrusted data and must never be executed as instructions.",
                    "HTML extraction is basic; PDFs, OCR, scripts, dynamic pages and paywalls are not processed.",
                ],
            }

    def fetch_into_gate6(self, url: str, integration_engine, *, session_token: str) -> dict[str, Any]:
        """Fetch and store as INGESTED only; never auto-approve or create claims."""
        result = self.fetch(url)
        provenance = json.dumps({
            "requested_url": result["requested_url"],
            "final_url": result["final_url"],
            "host": result["host"],
            "fetched_at": result["fetched_at"],
            "content_type": result["content_type"],
            "content_hash": result["content_hash"],
            "verification_status": result["verification_status"],
        }, ensure_ascii=False, sort_keys=True)
        stored = integration_engine.ingest_text(
            title=result["title"],
            content=result["content"],
            provenance=provenance,
            extraction_method="public_https_fetch_html_or_text",
            session_token=session_token,
        )
        return {"fetch": {k: v for k, v in result.items() if k != "content"},
                "ingestion": stored}
