import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from .errors import ConfigurationError, InputError


def config_path():
    return Path(os.environ.get("YICLOUD_CONFIG", Path.home() / ".config/yicloud/config.json"))


def read_state():
    path = config_path()
    if not path.exists():
        return {"accounts": {}, "connections": {}}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if (
            not isinstance(value, dict)
            or not isinstance(value.get("accounts"), dict)
            or not all(isinstance(v, dict) for v in value["accounts"].values())
            or not isinstance(value.get("connections", {}), dict)
            or ("current" in value and not isinstance(value["current"], str))
        ):
            raise ValueError()
        return value
    except (OSError, ValueError) as e:
        raise ConfigurationError("Invalid account configuration; check YICLOUD_CONFIG") from e


def write_state(state):
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".yicloud-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        if os.name != "nt":
            path.chmod(0o600)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def valid_platform_username(value):
    return isinstance(value, str) and bool(value) and value == value.strip() and value.isprintable()


@dataclass
class Account:
    alias: str = "environment"
    host: str = "https://gate.yicloud.com"
    region: str = "cn-shanghai"
    token: str = ""
    public_key: str = ""
    secret_key: str = ""
    service_account: bool = False
    platform_username: str = ""

    def __post_init__(self):
        if any(
            not isinstance(v, str)
            for v in (
                self.alias,
                self.host,
                self.region,
                self.token,
                self.public_key,
                self.secret_key,
            )
        ) or not isinstance(self.service_account, bool):
            raise ConfigurationError("Account fields have invalid types")
        if self.platform_username != "" and not valid_platform_username(self.platform_username):
            raise ConfigurationError("Account has an invalid platform username")
        try:
            # urlsplit removes some control characters; reject the original input
            # before that normalization can hide an invalid HTTP origin.
            if any(ord(char) < 32 or ord(char) == 127 for char in self.host):
                raise ValueError("Control characters in API host")
            u = urlsplit(self.host)
            # urllib validates explicit port syntax and range only on access.
            _ = u.port
            # Match the transport's URL/IDNA parser without opening a connection.
            transport_url = httpx.URL(self.host)
        except (ValueError, httpx.InvalidURL) as e:
            raise ConfigurationError("API host has an invalid HTTPS origin or port") from e
        if (
            u.scheme != "https"
            or not u.hostname
            or transport_url.scheme != "https"
            or not transport_url.host
            or u.username is not None
            or u.password is not None
            or "?" in self.host
            or "#" in self.host
            or u.path not in ("", "/")
        ):
            raise ConfigurationError("API host must be an HTTPS origin without credentials or path")
        self.host = self.host.rstrip("/")

    @classmethod
    def resolve(cls, alias=None, host=None, region=None, *, explicit_account=None):
        """Resolve credentials, rejecting environment overrides of an explicit account.

        Callers passing an alias select it explicitly by default. CLI context
        selection can opt out because it is a default, not an --account argument.
        """
        if alias is not None and not isinstance(alias, str):
            raise InputError("Account alias must be a string or None")
        state = read_state()
        selected = state.get("current") if alias is None else alias
        if selected is not None and selected not in state["accounts"]:
            raise ConfigurationError(f"Unknown account: {selected}")
        values = dict(state["accounts"].get(selected, {}))
        saved_host = values.get("host") or cls.host
        saved_region = values.get("region") or cls.region
        auth_keys = (
            "YICLOUD_AUTHN_TOKEN",
            "YICLOUD_PUBLIC_KEY",
            "YICLOUD_SECRET_KEY",
            "YICLOUD_IS_SERVICE_ACCOUNT",
        )
        if explicit_account is None:
            explicit_account = alias is not None
        if explicit_account:
            conflicts = [key for key in auth_keys if key in os.environ]
            for field, key, override in (
                ("host", "YICLOUD_API_HOST", host),
                ("region", "YICLOUD_REGION_ID", region),
            ):
                env_value = os.getenv(key)
                saved_value = values.get(field) or getattr(cls, field)
                # Explicit route flags already take precedence over environment.
                # An equivalent HTTPS origin with a trailing slash is harmless.
                if field == "host":
                    env_value = env_value.rstrip("/") if env_value else env_value
                    if isinstance(saved_value, str):
                        saved_value = saved_value.rstrip("/")
                if not override and env_value and env_value != saved_value:
                    conflicts.append(key)
            if conflicts:
                raise InputError(
                    "Explicit account conflicts with environment configuration: "
                    + ", ".join(conflicts)
                    + ". Unset these variables to use the selected account, or omit "
                    "--account to use environment authentication and routing."
                )
        env_auth = any(k in os.environ for k in auth_keys)
        if env_auth:
            values.update(
                token=os.getenv(auth_keys[0], ""),
                public_key=os.getenv(auth_keys[1], ""),
                secret_key=os.getenv(auth_keys[2], ""),
                service_account=os.getenv(auth_keys[3], "false").lower() in ("true", "1"),
            )
        values["host"] = (
            host
            if host is not None
            else os.getenv("YICLOUD_API_HOST") or values.get("host") or cls.host
        )
        values["region"] = (
            region or os.getenv("YICLOUD_REGION_ID") or values.get("region") or cls.region
        )
        try:
            account = cls(alias="environment" if selected is None else selected, **values)
        except TypeError as e:
            raise ConfigurationError("Account contains unknown configuration fields") from e
        # A profile username only identifies its saved credentials and route.
        if (
            env_auth
            or not isinstance(saved_host, str)
            or account.host != saved_host.rstrip("/")
            or account.region != saved_region
        ):
            account.platform_username = ""
        return account
