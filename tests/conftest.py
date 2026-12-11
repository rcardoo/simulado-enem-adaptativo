import numpy as np
import pandas as pd
import pytest

from simulado.config import ARQUIVO_BANCO, ARQUIVO_HABILIDADES


@pytest.fixture(scope="session")
def banco() -> pd.DataFrame:
    return pd.read_csv(ARQUIVO_BANCO)


@pytest.fixture(scope="session")
def habilidades() -> pd.DataFrame:
    return pd.read_csv(ARQUIVO_HABILIDADES)


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(42)
