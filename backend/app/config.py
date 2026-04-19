import json
import os
from pathlib import Path
from dataclasses import dataclass


@dataclass
class Settings:
    db_path: str
    log_dir: str
    anthropic_api_key_env: str
    llm_model: str
    llm_max_tokens: int
    amazon_match_window_days: int

    @property
    def anthropic_api_key(self) -> str:
        key = os.environ.get(self.anthropic_api_key_env, "")
        return key


def _load() -> Settings:
    config_path = Path(__file__).parent.parent / "config.json"
    with open(config_path) as f:
        data = json.load(f)
    return Settings(**data)


settings = _load()
