"""Test HMAC-SHA256 signature generation."""

import base64
import hashlib
import hmac

from zhihu_cli.auth.community import generate_sign


def test_generate_sign_returns_all_headers():
    result = generate_sign("my_key", "my_secret")
    assert "X-App-Key" in result
    assert "X-Timestamp" in result
    assert "X-Log-Id" in result
    assert "X-Sign" in result
    assert "X-Extra-Info" in result


def test_generate_sign_app_key_set_correctly():
    result = generate_sign("my_key", "my_secret")
    assert result["X-App-Key"] == "my_key"


def test_generate_sign_uses_custom_timestamp():
    result = generate_sign("key", "secret", timestamp=1234567890)
    assert result["X-Timestamp"] == "1234567890"


def test_generate_sign_uses_custom_log_id():
    result = generate_sign("key", "secret", log_id="custom_log_123")
    assert result["X-Log-Id"] == "custom_log_123"


def test_generate_sign_uses_custom_extra_info():
    result = generate_sign("key", "secret", extra_info="custom_extra")
    assert result["X-Extra-Info"] == "custom_extra"


def test_generate_sign_produces_valid_base64():
    result = generate_sign("key", "secret")
    # Should be valid base64 without padding issues
    sign = result["X-Sign"]
    decoded = base64.b64decode(sign)
    assert len(decoded) == 32  # SHA256 produces 32 bytes


def test_generate_sign_is_deterministic():
    """Same inputs produce same signature."""
    r1 = generate_sign("key", "secret", timestamp=1000, log_id="log1")
    r2 = generate_sign("key", "secret", timestamp=1000, log_id="log1")
    assert r1["X-Sign"] == r2["X-Sign"]


def test_generate_sign_differs_with_different_timestamps():
    r1 = generate_sign("key", "secret", timestamp=1000, log_id="log1")
    r2 = generate_sign("key", "secret", timestamp=2000, log_id="log1")
    assert r1["X-Sign"] != r2["X-Sign"]


def test_generate_sign_differs_with_different_keys():
    r1 = generate_sign("key1", "secret", timestamp=1000, log_id="log1")
    r2 = generate_sign("key2", "secret", timestamp=1000, log_id="log1")
    assert r1["X-Sign"] != r2["X-Sign"]


def test_generate_sign_matches_expected_hash():
    """Verify the HMAC-SHA256+Base64 algorithm with known values."""
    app_key = "test_key"
    app_secret = "test_secret"
    timestamp = 1740000000
    log_id = "test_log_001"

    result = generate_sign(app_key, app_secret, timestamp=timestamp, log_id=log_id)

    # Manually compute expected signature
    sign_string = f"app_key:{app_key}|ts:{timestamp}|logid:{log_id}|extra_info:"
    expected_sign = base64.b64encode(
        hmac.new(app_secret.encode(), sign_string.encode(), hashlib.sha256).digest()
    ).decode()

    assert result["X-Sign"] == expected_sign
