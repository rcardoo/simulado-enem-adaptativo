"""Baixa os dados públicos e monta o banco de questões e a tabela de habilidades.

Uso:
    python -m simulado.dados

Fontes:
    Texto das questões: maritaca-ai/enem (Hugging Face, Apache-2.0)
    Parâmetros TRI dos itens: microdados do ENEM (INEP), cópia no Zenodo (CC-BY-4.0)
    Nomes das habilidades: Matriz de Referência do ENEM (INEP)
"""

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

from simulado.config import ARQUIVO_BANCO, ARQUIVO_HABILIDADES, PASTA_BRUTOS

ANOS = (2022, 2023)
URL_QUESTOES = "https://huggingface.co/datasets/maritaca-ai/enem/resolve/main/{ano}.jsonl"
URL_ITENS = "https://zenodo.org/api/records/18801899/files/{arquivo}/content"
ARQUIVOS_ITENS = {2022: "2022 ITENS PROVA ENEM.csv", 2023: "2023 ITENS PROVAS ENEM.csv"}
URL_MATRIZ = "https://download.inep.gov.br/enem/outros_documentos/enem_matriz_de_referencia_v1.pdf"

ORDEM_AREAS_NA_MATRIZ = ["LC", "MT", "CN", "CH"]
MARCADOR_IMAGEM = "[[placeholder]]"


def caminho_questoes(ano: int) -> Path:
    return PASTA_BRUTOS / f"questoes_{ano}.jsonl"


def caminho_itens(ano: int) -> Path:
    return PASTA_BRUTOS / f"itens_{ano}.csv"


def caminho_matriz() -> Path:
    return PASTA_BRUTOS / "matriz_referencia.pdf"


def baixar(url: str, destino: Path) -> None:
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"Baixando {destino.name}...")
    requisicao = urllib.request.Request(url, headers={"User-Agent": "simulado-enem-adaptativo"})
    with urllib.request.urlopen(requisicao, timeout=60) as resposta:
        destino.write_bytes(resposta.read())


def baixar_dados_brutos() -> None:
    for ano in ANOS:
        baixar(URL_QUESTOES.format(ano=ano), caminho_questoes(ano))
        arquivo = urllib.parse.quote(ARQUIVOS_ITENS[ano])
        baixar(URL_ITENS.format(arquivo=arquivo), caminho_itens(ano))
    baixar(URL_MATRIZ, caminho_matriz())


def _enunciado(questao: dict) -> str:
    """Substitui cada imagem pela sua descrição textual da prova adaptada."""
    texto = questao["question"]
    for descricao in questao.get("description") or []:
        texto = texto.replace(MARCADOR_IMAGEM, f"*{descricao}*", 1)
    return texto.replace(MARCADOR_IMAGEM, "").strip()


def _melhor_caderno(itens_da_area: pd.DataFrame, gabarito: pd.Series) -> pd.DataFrame:
    """Caderno cujo gabarito, posição a posição, mais coincide com o gabarito do texto."""
    melhor, maior_taxa = None, -1.0
    for _, caderno in itens_da_area.groupby("CO_PROVA"):
        if caderno.IN_ITEM_ADAPTADO.max() == 1:
            continue
        caderno = caderno.drop_duplicates("CO_POSICAO").set_index("CO_POSICAO")
        comuns = caderno.index.intersection(gabarito.index)
        if comuns.empty:
            continue
        taxa = (caderno.loc[comuns, "TX_GABARITO"] == gabarito.loc[comuns]).mean()
        if taxa > maior_taxa:
            melhor, maior_taxa = caderno.reset_index(), taxa
    return melhor


def questoes_do_ano(ano: int) -> pd.DataFrame:
    with open(caminho_questoes(ano), encoding="utf-8") as arquivo:
        questoes = pd.DataFrame([json.loads(linha) for linha in arquivo])
    questoes["posicao"] = questoes.id.str.extract(r"(\d+)", expand=False).astype(int)
    gabarito = questoes.set_index("posicao").label

    itens = pd.read_csv(caminho_itens(ano), sep=";", encoding="latin-1")
    itens = itens[itens.TP_LINGUA.isna() | (itens.TP_LINGUA == 0)]
    cadernos = [_melhor_caderno(da_area, gabarito) for _, da_area in itens.groupby("SG_AREA")]

    ligado = pd.concat(cadernos).merge(questoes, left_on="CO_POSICAO", right_on="posicao")
    validas = ligado[(ligado.IN_ITEM_ABAN == 0) & ligado.NU_PARAM_B.notna() & (ligado.label == ligado.TX_GABARITO)]
    return pd.DataFrame(
        {
            "id": f"{ano}_" + validas.posicao.astype(str).str.zfill(3),
            "ano": ano,
            "area": validas.SG_AREA,
            "habilidade": validas.CO_HABILIDADE.astype(int),
            "a": validas.NU_PARAM_A,
            "b": validas.NU_PARAM_B,
            "c": validas.NU_PARAM_C,
            "gabarito": validas.TX_GABARITO,
            "enunciado": validas.apply(_enunciado, axis=1),
            "alternativas": validas.alternatives.apply(json.dumps, ensure_ascii=False),
        }
    )


def montar_banco() -> pd.DataFrame:
    return pd.concat([questoes_do_ano(ano) for ano in ANOS]).reset_index(drop=True)


def extrair_habilidades(pdf: Path) -> pd.DataFrame:
    """Lê as habilidades H1 a H30 de cada área na Matriz de Referência do ENEM."""
    texto = "\n".join(pagina.extract_text() for pagina in PdfReader(pdf).pages)
    inicio_habilidade = re.compile(r"^H(\d+)\s*[–-]\s*(.*)")
    fim_de_bloco = re.compile(r"^(Compet[eê]ncia|H\d+\s*[–-])")

    habilidades, indice_area, atual = [], -1, None
    for linha in (bruta.strip() for bruta in texto.splitlines()):
        encontrada = inicio_habilidade.match(linha)
        if encontrada:
            if atual:
                habilidades.append(atual)
            numero = int(encontrada.group(1))
            if numero == 1:
                indice_area += 1
            atual = {"area": ORDEM_AREAS_NA_MATRIZ[indice_area], "habilidade": numero, "texto": encontrada.group(2)}
        elif atual and linha and not fim_de_bloco.match(linha) and not linha.isdigit():
            if atual["texto"].endswith((".", ";")):
                habilidades.append(atual)
                atual = None
            else:
                atual["texto"] += " " + linha
    if atual:
        habilidades.append(atual)

    tabela = pd.DataFrame(habilidades)
    tabela["texto"] = tabela.texto.str.replace(r"\s+", " ", regex=True).str.strip().str.rstrip(".;")
    return tabela


def main() -> None:
    baixar_dados_brutos()

    banco = montar_banco()
    banco.to_csv(ARQUIVO_BANCO, index=False)
    print(f"{len(banco)} questões salvas em {ARQUIVO_BANCO.name}")
    print(banco.groupby("area").b.agg(["count", "min", "median", "max"]).round(2).to_string())

    habilidades = extrair_habilidades(caminho_matriz())
    habilidades.to_csv(ARQUIVO_HABILIDADES, index=False)
    print(f"{len(habilidades)} habilidades salvas em {ARQUIVO_HABILIDADES.name}")


if __name__ == "__main__":
    main()
