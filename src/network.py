"""Small, testable helpers for deriving client addresses behind trusted proxies."""
from __future__ import annotations

import ipaddress
from collections.abc import Iterable


def _ip(value: str):
    try:
        return ipaddress.ip_address(str(value or "").strip())
    except ValueError:
        return None


def _is_trusted(address, networks) -> bool:
    return any(address.version == network.version and address in network for network in networks)


def client_ip(peer: str, forwarded_for: str = "", trusted_proxy_cidrs: Iterable[str] = ()) -> str:
    """Return the socket peer unless it is trusted to forward a client chain.

    When the immediate peer is trusted, walk X-Forwarded-For from right to left,
    skipping only trusted proxy hops. This prevents a client-supplied leftmost
    value from changing its own rate-limit identity when proxies append headers.
    A proxy must overwrite or correctly append X-Forwarded-For; never trust the
    header from a peer outside the explicitly configured CIDRs.
    """
    peer_address = _ip(peer)
    if peer_address is None:
        return "?"
    networks = []
    for value in trusted_proxy_cidrs:
        try:
            networks.append(ipaddress.ip_network(str(value).strip(), strict=False))
        except ValueError:
            continue
    if not forwarded_for or not _is_trusted(peer_address, networks):
        return peer_address.compressed

    chain = [part.strip() for part in str(forwarded_for).split(",")]
    addresses = [_ip(part) for part in chain]
    # A malformed chain is not partially trusted. Fall back to the socket peer.
    if not addresses or any(address is None for address in addresses):
        return peer_address.compressed

    current = peer_address
    for candidate in reversed(addresses):
        if not _is_trusted(current, networks):
            break
        current = candidate
    return current.compressed
