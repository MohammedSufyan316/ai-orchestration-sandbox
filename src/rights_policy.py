"""Fail-closed checks for asset rights metadata."""

from urllib.parse import urlsplit


_ALLOWED_LICENSE_TYPES = {"public_domain", "cc0", "cc_by", "licensed"}


def _non_empty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _is_http_url(value):
    if not _non_empty_string(value) or any(char.isspace() for char in value):
        return False

    try:
        parsed = urlsplit(value)
        # Accessing port validates its syntax/range; hostname ensures there is
        # an authority rather than a URL such as ``https:///path``.
        port = parsed.port
        return (
            parsed.scheme.lower() in {"http", "https"}
            and parsed.hostname is not None
            and bool(parsed.hostname)
            and (port is None or 0 < port < 65536)
        )
    except ValueError:
        return False


def evaluate_asset_rights(asset):
    """Return eligibility and human-readable reasons for an asset record.

    The input is expected to be a mapping containing rights metadata. Invalid
    input and every failed check are reported without raising exceptions.
    """
    reasons = []

    if not isinstance(asset, dict):
        return {
            "eligible": False,
            "reasons": ["Asset must be a dictionary."],
        }

    if asset.get("rights_status") != "verified":
        reasons.append('Rights status must be exactly "verified".')

    license_type = asset.get("license_type")
    if not isinstance(license_type, str) or license_type not in _ALLOWED_LICENSE_TYPES:
        reasons.append("License type is missing or unsupported.")

    if not _non_empty_string(asset.get("evidence_id")):
        reasons.append("Evidence ID must be a non-empty string.")

    if not _is_http_url(asset.get("evidence_url")):
        reasons.append("Evidence URL must be a valid HTTP or HTTPS URL.")

    if license_type == "cc_by" and not _non_empty_string(asset.get("attribution")):
        reasons.append("Attribution must be provided for cc_by assets.")

    return {"eligible": not reasons, "reasons": reasons}
