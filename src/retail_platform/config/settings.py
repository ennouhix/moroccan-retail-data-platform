from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    postgres_user: str
    postgres_password: str = field(repr=False)
    postgres_db: str
    postgres_port: int
    data_dir: Path

    @property
    def dsn(self) -> dict[str, str | int]:
        return {
            "host": "localhost",
            "port": self.postgres_port,
            "dbname": self.postgres_db,
            "user": self.postgres_user,
            "password": self.postgres_password,
        }


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def load_settings(env_path: Path | None = None) -> Settings:
    root = Path(__file__).resolve().parents[3]
    values = read_env(env_path or root / ".env")
    return Settings(
        postgres_user=values["POSTGRES_USER"],
        postgres_password=values["POSTGRES_PASSWORD"],
        postgres_db=values["POSTGRES_DB"],
        postgres_port=int(values.get("POSTGRES_PORT", "5432")),
        data_dir=root / "data" / "generated",
    )
