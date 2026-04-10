import os
from dotenv import load_dotenv

load_dotenv()


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes")


SSL_VERIFY: bool = _parse_bool(os.getenv("BCC_SSL_VERIFY"), default=False)

OXR_API_KEY: str | None = os.getenv("OXR_API_KEY")
