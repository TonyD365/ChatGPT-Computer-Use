import json
from pathlib import Path

import pytest

from app.config import ConfigManager
from app.context import AppContext
from app.security.token import FileTokenStore, TokenManager


@pytest.fixture
def tmp_config(tmp_path):
    cfg_path = tmp_path / "config.json"
    defaults = Path(__file__).resolve().parents[1] / "config" / "default_config.json"
    cm = ConfigManager(config_path=cfg_path, defaults_path=defaults)
    return cm


@pytest.fixture
def allowed_dir(tmp_path):
    d = tmp_path / "sandbox"
    d.mkdir()
    return d


@pytest.fixture
def ctx(tmp_config, allowed_dir, tmp_path):
    tmp_config.set("permissions.allowed_directories", [str(allowed_dir)])
    tmp_config.set("security.allow_file_delete", True)
    tmp_config.save()
    context = AppContext(config=tmp_config)
    # Use an isolated file token store for tests.
    context.tokens = TokenManager(store=FileTokenStore(path=tmp_path / ".token"))
    return context
