"""Bearer token + timestamp authentication for Zhihu Data API.

Generates headers with Bearer authorization and required X-Request-Timestamp.
"""

import time


def get_data_headers(bearer_token: str, timestamp: int | None = None) -> dict[str, str]:
    """Build authentication headers for Data API requests.

    Args:
        bearer_token: Access secret from Zhihu Open Platform
        timestamp: Unix seconds timestamp (auto-generated if None)

    Returns:
        Dict with keys: Authorization, X-Request-Timestamp, Content-Type
    """
    ts = timestamp or int(time.time())
    return {
        "Authorization": f"Bearer {bearer_token}",
        "X-Request-Timestamp": str(ts),
        "Content-Type": "application/json",
    }
