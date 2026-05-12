"""HMAC-SHA256 signature generation for Zhihu Community API.

Constructs the 5 required authentication headers:
  X-App-Key, X-Timestamp, X-Log-Id, X-Sign, X-Extra-Info

Signature algorithm:
  1. Build sign string: app_key:{key}|ts:{ts}|logid:{logid}|extra_info:{extra}
  2. HMAC-SHA256 with app_secret as key
  3. Base64 encode the result
"""

import base64
import hashlib
import hmac
import time
import uuid


def generate_sign(
    app_key: str,
    app_secret: str,
    timestamp: int | None = None,
    log_id: str | None = None,
    extra_info: str = "",
) -> dict[str, str]:
    """Generate HMAC-SHA256 signature and return all required auth headers.

    Args:
        app_key: User token (zhihu user identifier)
        app_secret: Application secret key
        timestamp: Unix seconds timestamp (auto-generated if None)
        log_id: Request log ID for tracing (auto-generated if None)
        extra_info: Extra info string, passed through as-is

    Returns:
        Dict with keys: X-App-Key, X-Timestamp, X-Log-Id, X-Sign, X-Extra-Info
    """
    ts = timestamp or int(time.time())
    log = log_id or str(uuid.uuid4())

    sign_string = f"app_key:{app_key}|ts:{ts}|logid:{log}|extra_info:{extra_info}"

    h = hmac.new(app_secret.encode("utf-8"), sign_string.encode("utf-8"), hashlib.sha256)
    sign = base64.b64encode(h.digest()).decode("utf-8")

    return {
        "X-App-Key": app_key,
        "X-Timestamp": str(ts),
        "X-Log-Id": log,
        "X-Sign": sign,
        "X-Extra-Info": extra_info,
    }
