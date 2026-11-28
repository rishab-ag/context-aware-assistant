from pathlib import Path

import pytest

from pilot.llm.client import ConfigurationError, CredentialsError
from pilot.runtime import initialize_runtime


@pytest.fixture(autouse=True)
def clear_env(monkeypatch):
    for name in ("PILOT_MODEL", "PILOT_LIVE_MODEL", "PILOT_API_KEY_ENV", "OPENAI_API_KEY", "PILOT_DATA_DIR", "PILOT_INPUT_PRICE_PER_MILLION", "PILOT_CACHED_INPUT_PRICE_PER_MILLION", "PILOT_OUTPUT_PRICE_PER_MILLION"):
        monkeypatch.delenv(name, raising=False)


def test_single_env_initializes_databases_and_pricing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('.env').write_text('OPENAI_API_KEY=test-only-key\nPILOT_MODEL=test-model\nPILOT_INPUT_PRICE_PER_MILLION=1\nPILOT_CACHED_INPUT_PRICE_PER_MILLION=0.1\nPILOT_OUTPUT_PRICE_PER_MILLION=2\n')
    r = initialize_runtime()
    assert r.llm.config.model == 'test-model'
    assert str(r.data_dir) == 'data'
    assert (tmp_path / 'data' / 'pilot.sqlite3').is_file()
    assert (tmp_path / 'data' / 'telemetry.sqlite3').is_file()
    assert str(r.llm.config.pricing.output) == '2'


def test_environment_precedence_and_explicit_data_dir(tmp_path, monkeypatch):
    env = tmp_path / '.env'
    env.write_text('OPENAI_API_KEY=test-only-key\nPILOT_MODEL=file-model\n')
    monkeypatch.setenv('PILOT_MODEL', 'environment-model')
    r = initialize_runtime(env, data_dir=tmp_path / 'custom')
    assert r.llm.config.model == 'environment-model'
    assert r.store.path.parent == tmp_path / 'custom'


def test_existing_live_model_and_missing_credentials(tmp_path, monkeypatch):
    env = tmp_path / '.env'
    env.write_text('PILOT_LIVE_MODEL=test-model\n')
    with pytest.raises(CredentialsError): initialize_runtime(env, data_dir=tmp_path)
    monkeypatch.setenv('OPENAI_API_KEY', 'test-only-key')
    assert initialize_runtime(env, data_dir=tmp_path).llm.config.model == 'test-model'


def test_partial_rates_and_missing_model_fail(tmp_path, monkeypatch):
    with pytest.raises(ConfigurationError): initialize_runtime(tmp_path / 'missing', data_dir=tmp_path)
    monkeypatch.setenv('PILOT_MODEL', 'test-model')
    monkeypatch.setenv('PILOT_INPUT_PRICE_PER_MILLION', '1')
    with pytest.raises(ConfigurationError): initialize_runtime(tmp_path / 'missing', data_dir=tmp_path)
