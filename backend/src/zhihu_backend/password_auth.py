from __future__ import annotations

from pathlib import Path


class PasswordAuthError(RuntimeError):
    pass


def verify_password_user(users_file: str, email: str, password: str) -> dict | None:
    credentials_path = Path(users_file)
    if not credentials_path.exists():
        raise PasswordAuthError("Password login is not configured")

    normalized_email = email.strip().lower()
    if not normalized_email or not password:
        return None

    for raw_line in credentials_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        stored_email, stored_password, display_name = _parse_line(line)
        if stored_email.lower() == normalized_email and stored_password == password:
            return {
                "email": stored_email,
                "fullname": display_name or stored_email,
            }

    return None


def _parse_line(line: str) -> tuple[str, str, str]:
    if "," in line:
        parts = [part.strip() for part in line.split(",", 2)]
    else:
        parts = [part.strip() for part in line.split(":", 2)]

    if len(parts) < 2:
        return "", "", ""

    email = parts[0]
    password = parts[1]
    display_name = parts[2] if len(parts) > 2 else ""
    return email, password, display_name
