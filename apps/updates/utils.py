"""URL canonicalization utilities for preventing duplicate technology updates."""

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_QUERY_PARAMS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
    "ref_src",
    "source",
}


def canonicalize_url(raw_url: str) -> str:
    """
    Normalize a source URL for reliable deduplication:
    - Lowercase scheme and host
    - Remove default HTTP/HTTPS ports
    - Strip URL fragments
    - Strip common UTM/tracking query parameters and sort remaining query params
    - Strip trailing slash on non-root paths
    """
    url = (raw_url or "").strip()
    if not url:
        return ""

    parsed = urlparse(url)
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()

    if netloc.endswith(":80") and scheme == "http":
        netloc = netloc[:-3]
    elif netloc.endswith(":443") and scheme == "https":
        netloc = netloc[:-4]

    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_QUERY_PARAMS
    ]
    filtered_query.sort(key=lambda pair: (pair[0], pair[1]))
    query = urlencode(filtered_query)

    return urlunparse((scheme, netloc, path, "", query, ""))
