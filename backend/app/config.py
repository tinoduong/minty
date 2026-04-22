import json
from pathlib import Path
from dataclasses import dataclass


@dataclass
class Settings:
    db_path: str
    log_dir: str
    anthropic_api_key: str
    llm_model: str
    llm_max_tokens: int
    amazon_match_window_days: int


def _load() -> Settings:
    config_path = Path(__file__).parent.parent / "config.json"
    with open(config_path) as f:
        data = json.load(f)
    return Settings(**data)


settings = _load()
