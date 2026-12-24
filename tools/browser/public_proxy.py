"""Forward browser HTTP(S) through sockets pinned to a verified public address."""

import ipaddress
import select
import socket
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit, urlunsplit

from core.security import _is_public_ip, is_safe_url


def _connect_public(url: str) -> socket.socket:
    allowed, reason = is_safe_url(url)
    if not allowed:
        raise OSError(reason)

    parts = urlsplit(url)
    if parts.port == 0:
        raise OSError("Destination port is invalid.")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    addresses = socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)
    # Connect to the numeric address we check here. No DNS lookup happens at connect.
    if not addresses or not all(_is_public_ip(ipaddress.ip_address(info[4][0]))
                                for info in addresses):
        raise OSError("Destination does not resolve exclusively to public addresses.")

    for family, kind, protocol, _, address in addresses:
        upstream = socket.socket(family, kind, protocol)
        try:
            upstream.settimeout(10)
            upstream.connect(address)
            return upstream
        except OSError:
            upstream.close()
    raise OSError("Could not connect to the public destination.")


def _relay(left: socket.socket, right: socket.socket) -> None:
    peers = {left: right, right: left}
    readers = list(peers)
    while readers:
        ready, _, _ = select.select(readers, [], [], 60)
        if not ready:
            return
        for reader in ready:
            data = reader.recv(65536)
            if data:
                peers[reader].sendall(data)
            else:
                readers.remove(reader)
                peers[reader].shutdown(socket.SHUT_WR)


class _PublicProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # Any bytes after the request headers (including upload data) go to the relay.
    rbufsize = 0

    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def log_message(self, *args):
        pass  # URLs and headers do not belong in terminal logs.

    def do_CONNECT(self):
        self.close_connection = True
        try:
            target = urlsplit("//" + self.path)
            if (not target.hostname or target.port is None or target.username is not None
                    or target.path or target.query or target.fragment):
                raise ValueError
            upstream = _connect_public("https://" + target.netloc)
        except (OSError, ValueError):
            self.send_error(502, "Public destination unavailable")
            return

        # The browser speaks TLS directly to the site and verifies its certificate.
        with upstream:
            try:
                self.send_response_only(200, "Connection Established")
                self.end_headers()
                _relay(self.connection, upstream)
            except OSError:
                pass

    def _forward_http(self):
        self.close_connection = True
        try:
            target = urlsplit(self.path)
            if target.scheme != "http" or not target.hostname or target.username is not None:
                raise ValueError
            upstream = _connect_public(self.path)
        except (OSError, ValueError):
            self.send_error(502, "Public destination unavailable")
            return

        path = urlunsplit(("", "", target.path or "/", target.query, ""))
        headers = [f"{self.command} {path} HTTP/1.1", f"Host: {target.netloc}", "Connection: close"]
        excluded = {"host", "connection", "proxy-connection", "proxy-authorization"}
        headers.extend(f"{name}: {value}" for name, value in self.headers.items()
                       if name.lower() not in excluded)
        with upstream:
            try:
                upstream.sendall(("\r\n".join(headers) + "\r\n\r\n").encode("latin-1"))
                _relay(self.connection, upstream)
            except (OSError, UnicodeError):
                pass

    do_GET = do_HEAD = do_POST = do_OPTIONS = do_PUT = do_PATCH = do_DELETE = _forward_http


@contextmanager
def public_browser_proxy():
    """Provide an ephemeral loopback proxy only for the lifetime of the browser."""
    with ThreadingHTTPServer(("127.0.0.1", 0), _PublicProxyHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()
