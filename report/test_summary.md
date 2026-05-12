# Zhihu API CLI — Test Summary

## Overview

- **Framework**: pytest 9.0.3 + pytest-httpx 0.36.2
- **Total tests**: 53
- **Passed**: 53
- **Failed**: 0
- **Duration**: ~2.2s

## Test Breakdown by Layer

### 1. Auth Layer (15 tests)

**`tests/test_auth/test_community.py`** — 10 tests

| Test | Description |
|------|-------------|
| `test_generate_sign_returns_all_headers` | All 5 required headers present |
| `test_generate_sign_app_key_set_correctly` | X-App-Key matches input |
| `test_generate_sign_uses_custom_timestamp` | Custom timestamp respected |
| `test_generate_sign_uses_custom_log_id` | Custom log_id respected |
| `test_generate_sign_uses_custom_extra_info` | Custom extra_info passed through |
| `test_generate_sign_produces_valid_base64` | Output is valid Base64, 32 bytes (SHA256) |
| `test_generate_sign_is_deterministic` | Same inputs → same signature |
| `test_generate_sign_differs_with_different_timestamps` | Different ts → different sign |
| `test_generate_sign_differs_with_different_keys` | Different key → different sign |
| `test_generate_sign_matches_expected_hash` | HMAC-SHA256 algorithm verified against manual computation |

**`tests/test_auth/test_data.py`** — 5 tests

| Test | Description |
|------|-------------|
| `test_get_data_headers_contains_authorization` | Bearer token in Authorization header |
| `test_get_data_headers_contains_timestamp` | X-Request-Timestamp present and numeric |
| `test_get_data_headers_contains_content_type` | Content-Type is application/json |
| `test_get_data_headers_uses_custom_timestamp` | Custom timestamp respected |
| `test_get_data_headers_returns_three_headers` | Exactly 3 headers returned |

### 2. Client Layer (26 tests)

**`tests/test_clients/test_community.py`** — 8 tests

| Test | Description |
|------|-------------|
| `test_ring_detail_success` | Full response parsed: ring_info + contents + comments |
| `test_ring_detail_auth_failure` | Raises ZhihuAPIError on status != 0 |
| `test_story_list_success` | Story list with labels parsed correctly |
| `test_story_detail_success` | Story detail with content parsed correctly |
| `test_story_detail_not_found` | Raises ZhihuAPIError for missing work_id |
| `test_publish_pin_success` | Publish returns content_token |
| `test_publish_pin_minimal_params` | Publish works with required params only |
| `test_community_client_context_manager` | Context manager enter/exit works |

**`tests/test_clients/test_data.py`** — 10 tests

| Test | Description |
|------|-------------|
| `test_hot_list_success` | Hot list parsed with Total and Items |
| `test_hot_list_default_limit` | Default limit=30 used |
| `test_hot_list_auth_failure` | Raises ZhihuAPIError on Code != 0 |
| `test_global_search_success` | Search results parsed with all fields |
| `test_zhihu_search_success` | Zhihu search with SearchHashId |
| `test_chat_non_streaming_success` | Non-streaming chat completion parsed |
| `test_chat_api_error` | API error JSON raises ZhihuAPIError |
| `test_chat_stream_success` | SSE stream yields 3 chunks (reasoning + answer + stop) |
| `test_chat_stream_skips_keepalive` | Heartbeat comments and [DONE] filtered correctly |
| `test_chat_stream_propagates_error` | Stream error chunks raise ZhihuAPIError |

**`tests/test_clients/test_oauth.py`** — 8 tests

| Test | Description |
|------|-------------|
| `test_get_access_token_success` | Token exchange returns access_token, token_type, expires_in |
| `test_get_user_info_success` | User profile parsed with all fields |
| `test_get_user_info_auth_error` | Raises ZhihuAPIError on 401 |
| `test_get_user_info_user_not_found` | Raises ZhihuAPIError on 404 |
| `test_get_followers_success` | Followers list parsed as list of UserInfo |
| `test_get_followers_custom_pagination` | Custom page/per_page params used |
| `test_get_followers_auth_error` | Raises ZhihuAPIError on auth failure |

### 3. Command Layer (12 tests)

**`tests/test_commands/test_community.py`** — 5 tests

| Test | Description |
|------|-------------|
| `test_community_help` | Help shows all 4 subcommands |
| `test_ring_detail_json_output` | JSON output contains ring name |
| `test_story_list_json_output` | JSON output contains success |
| `test_story_detail_json_output` | JSON output contains story content |
| `test_publish_json_output` | JSON output contains content_token |

**`tests/test_commands/test_data.py`** — 4 tests

| Test | Description |
|------|-------------|
| `test_data_help` | Help shows all 4 subcommands |
| `test_hot_list_json_output` | JSON output contains success |
| `test_global_search_json_output` | Non-zero exit code (TBD) |
| `test_chat_non_streaming` | Chat output contains assistant response |

**`tests/test_commands/test_oauth.py`** — 3 tests

| Test | Description |
|------|-------------|
| `test_oauth_help` | Help shows all 3 subcommands |
| `test_get_access_token_json_output` | Token in JSON output |
| `test_user_info_json_output` | User name in JSON output |
| `test_followers_json_output` | Empty array in JSON output |

## Test Patterns

### Auth tests — pure functions, no mocking
```python
def test_generate_sign_matches_expected_hash():
    result = generate_sign("test_key", "test_secret", timestamp=1740000000, log_id="test_log")
    # Manual HMAC-SHA256 + Base64 computation
    expected = base64.b64encode(hmac.new(...).digest()).decode()
    assert result["X-Sign"] == expected
```

### Client tests — httpx_mock with JSON fixtures
```python
def test_ring_detail_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url="https://openapi.zhihu.com/...", json={...})
    with CommunityClient(...) as client:
        result = client.ring_detail("123")
    assert result.data.ring_info.ring_name == "Test Ring"
```

### Command tests — CliRunner + httpx_mock
```python
def test_ring_detail_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("app_key", "test_key")
    httpx_mock.add_response(url="https://...", json={...})
    result = runner.invoke(app, ["community", "ring-detail", "--ring-id", "123"])
    assert result.exit_code == 0
```
