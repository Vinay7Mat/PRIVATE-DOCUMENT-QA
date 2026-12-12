"""Fetch a bounded public source, never follow links found in its contents."""
import ipaddress
import re
import socket
from urllib.parse import urlsplit, urljoin, parse_qs, quote

import urllib3
import certifi

LIMIT = 100 * 1024 * 1024
YT = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}


def parse(url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.port not in (443, None)
            or u.username is not None or "\\" in url or any(c.isspace() for c in url)):
        raise ValueError("Use a public HTTPS link without credentials or a custom port.")
    return u


def public_ip(host):
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    for _, _, _, _, addr in addresses:
        ip = ipaddress.ip_address(addr[0])
        if not ip.is_global or ip.is_multicast or getattr(ip, "ipv4_mapped", None):
            raise ValueError("Private and reserved addresses are blocked.")
    return addresses[0][4][0]


def fetch(url, accept="*/*"):
    for _ in range(5):
        u = parse(url)
        host = u.hostname.encode("idna").decode()
        pool = urllib3.HTTPSConnectionPool(public_ip(host), port=443, server_hostname=host,
                                         ca_certs=certifi.where(), assert_hostname=host, cert_reqs="CERT_REQUIRED",
                                         timeout=urllib3.Timeout(connect=8, read=25))
        try:
            path = quote(u.path or "/", safe="/%:@-._~!$&'()*+,;=")
            if u.query:
                path += "?" + u.query
            r = pool.urlopen("GET", path, redirect=False, retries=False, preload_content=False,
                             headers={"Host": host, "Accept": accept, "User-Agent": "ReviewDesk/1.0",
                                      "Accept-Encoding": "identity"})
            try:
                if r.status in (301, 302, 303, 307, 308):
                    url = urljoin(url, r.headers["Location"])
                    continue
                if r.status != 200:
                    raise ValueError(f"Source returned HTTP {r.status}.")
                kind = r.headers.get("Content-Type", "").split(";")[0].lower()
                if r.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("Compressed responses are unsupported.")
                limit = LIMIT if kind.startswith("video/") else 3 * 1024 * 1024
                body = r.read(limit + 1, decode_content=False)
                if len(body) > limit:
                    raise ValueError("Source exceeds the download limit.")
                return body, kind, url
            finally:
                r.close()
        finally:
            pool.close()
    raise ValueError("Too many redirects.")


def youtube_id(u):
    parts = u.path.strip("/").split("/")
    if u.hostname == "youtu.be":
        key = parts[0]
    elif parts[0] in ("shorts", "embed", "live") and len(parts) > 1:
        key = parts[1]
    else:
        key = parse_qs(u.query).get("v", [""])[0]
    if not re.fullmatch(r"[\w-]{11}", key, re.ASCII):
        raise ValueError("Paste a single YouTube video link.")
    return key


def youtube(key):
    from yt_dlp import YoutubeDL

    opts = dict(quiet=True, noplaylist=True, skip_download=True, socket_timeout=15,
                retries=1, cachedir=False, format="best[protocol=https][ext=mp4][height<=720]")
    with YoutubeDL(opts) as dl:
        info = dl.extract_info("https://www.youtube.com/watch?v=" + key, download=False)
    if info.get("is_live") or (info.get("duration") or 0) > 600:
        raise ValueError("Choose a recording up to ten minutes.")
    body, kind, _ = fetch(info["url"])
    if kind != "video/mp4":
        raise ValueError("No combined audio/video stream. Upload an authorized copy.")
    return body


def source(url):
    from bs4 import BeautifulSoup

    u = parse(url)
    if u.hostname in YT:
        return "mp4", youtube(youtube_id(u)), url
    parts = u.path.strip("/").split("/")
    accept = "*/*"
    if u.hostname == "github.com" and len(parts) >= 2:
        owner, repo = parts[:2]
        if not all(re.fullmatch(r"[\w.-]+", s) and s not in (".", "..") for s in (owner, repo)):
            raise ValueError("Invalid repository.")
        if len(parts) == 2:
            url = f"https://api.github.com/repos/{owner}/{repo}/readme"
            accept = "application/vnd.github.raw+json"
        elif len(parts) >= 5 and parts[2] == "blob":
            url = f"https://raw.githubusercontent.com/{owner}/{repo}/" + "/".join(parts[3:])
    body, kind, final = fetch(url, accept)
    if kind in ("video/mp4", "video/webm", "video/quicktime"):
        return {"video/mp4": "mp4", "video/webm": "webm", "video/quicktime": "mov"}[kind], body, final
    if kind == "text/html":
        soup = BeautifulSoup(body, "html.parser")
        for node in soup.select("script,style,nav,footer,noscript,form"):
            node.decompose()
        text = (soup.find("article") or soup.find("main") or soup).get_text("\n", strip=True)
    elif kind.startswith("text/") or kind in ("application/json", "application/vnd.github.raw+json"):
        text = body.decode("utf-8-sig", errors="replace")
    else:
        raise ValueError("Use HTML, a public text file or a direct video link.")
    if not text.strip():
        raise ValueError("No readable text returned.")
    return "text", text, final
