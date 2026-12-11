"""Caminhos e constantes compartilhadas pelo projeto."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "data"
PASTA_BRUTOS = PASTA_DADOS / "bruto"

ARQUIVO_BANCO = PASTA_DADOS / "banco.csv"
ARQUIVO_HABILIDADES = PASTA_DADOS / "habilidades.csv"
ARQUIVO_AGENTES = PASTA_DADOS / "agentes.npz"
ARQUIVO_RESULTADOS = PASTA_DADOS / "resultados.csv"

AREAS = {
    "LC": "Linguagens",
    "CH": "Ciências Humanas",
    "CN": "Ciências da Natureza",
    "MT": "Matemática",
}
ORDEM_AREAS = ["LC", "CH", "CN", "MT"]
QUESTOES_POR_AREA = 45

AUTOR = "rcardoo"
URL_AUTOR = "https://github.com/rcardoo"
