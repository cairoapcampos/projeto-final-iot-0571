import pytest
from ia.treinamento import treinar


@pytest.fixture
def modelo(tmp_path, monkeypatch):
    monkeypatch.setenv("RUN_ID", "teste-0571")
    return treinar(tmp_path / "modelo_teste")
