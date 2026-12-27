"""Checksums for registered client ZIPs, including the last pre-checksum beta03 IDs."""
import hashlib


def check_checksum(channel, key, entry, *, path=None, digest=None):
    if "sha256" not in entry and 0 < int(key) <= {"master": 219, "admin": 3}.get(channel, 0):
        return
    if digest is None:
        h = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        digest = h.hexdigest()
    expected = entry.get("sha256")
    if not isinstance(expected, str) or expected.lower() != digest:
        raise ValueError(f"Missing or mismatched ZIP SHA-256: {channel}/{key}")
