from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit
from collections.abc import Mapping

from .database import connect_db

PARTNERS = {
    "1xbet": ("1XBET", 10),
    "melbet": ("MELBET", 20),
}
MAX_URL_LENGTH = 2048


class PartnerValidationError(ValueError):
    """Raised when an administrator submits an unsafe or malformed destination."""


class PartnerStoreUnavailable(Exception):
    """Raised when the persistent partner settings cannot be read or written."""


def validate_partner_url(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    value = value.strip()
    if len(value) > MAX_URL_LENGTH or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise PartnerValidationError("L’URL doit faire 2 048 caractères maximum et ne contenir aucun caractère de contrôle.")
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        if parsed.port not in (None, 443):
            raise PartnerValidationError("L’URL doit utiliser le port HTTPS standard.")
    except ValueError:
        raise PartnerValidationError("Saisissez une URL HTTPS valide.") from None
    if parsed.scheme.lower() != "https" or not parsed.netloc or not hostname:
        raise PartnerValidationError("Les liens d’inscription doivent commencer par https://.")
    if parsed.username or parsed.password or "@" in parsed.netloc:
        raise PartnerValidationError("L’URL ne doit pas contenir d’identifiant ou de mot de passe.")
    if hostname.endswith((".localhost", ".local")) or hostname.lower() == "localhost":
        raise PartnerValidationError("Une adresse locale n’est pas autorisée.")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise PartnerValidationError("Utilisez le domaine officiel du partenaire, pas une adresse IP.")
    if "." not in hostname:
        raise PartnerValidationError("Saisissez un nom de domaine public valide.")
    return value


def get_partner_links() -> dict[str, str | None]:
    connection = None
    try:
        connection = connect_db()
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT partner_key, affiliate_url, is_active "
                "FROM affiliate_partners WHERE partner_key IN (%s, %s)",
                tuple(PARTNERS),
            )
            rows = cursor.fetchall()
        result: dict[str, str | None] = {key: None for key in PARTNERS}
        for row in rows:
            key = row.get("partner_key")
            if key not in PARTNERS or not row.get("is_active"):
                continue
            try:
                result[key] = validate_partner_url(row.get("affiliate_url"))
            except PartnerValidationError:
                # An invalid stored value is never exposed to the public page.
                result[key] = None
        return result
    except Exception:
        raise PartnerStoreUnavailable("partner_store_unavailable") from None
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass


def save_partner_links(values: Mapping[str, str | None]) -> dict[str, str | None]:
    clean = {key: validate_partner_url(values.get(key)) for key in PARTNERS}
    connection = None
    try:
        connection = connect_db()
        with connection.cursor() as cursor:
            for key, (display_name, sort_order) in PARTNERS.items():
                cursor.execute(
                    "INSERT INTO affiliate_partners "
                    "(partner_key, display_name, affiliate_url, promo_code, sort_order, is_active) "
                    "VALUES (%s, %s, %s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE affiliate_url = VALUES(affiliate_url), "
                    "promo_code = VALUES(promo_code), is_active = VALUES(is_active)",
                    (key, display_name, clean[key], "LTAR1", sort_order, clean[key] is not None),
                )
        connection.commit()
        return clean
    except Exception:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        raise PartnerStoreUnavailable("partner_store_unavailable") from None
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
