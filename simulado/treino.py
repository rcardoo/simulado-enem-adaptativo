"""Treina um agente por área e compara com as políticas de referência.

Uso:
    python -m simulado.treino             treina, avalia e salva os agentes e os resultados
    python -m simulado.treino --avaliar   apenas avalia os agentes já salvos
"""

import argparse
import time

import numpy as np
import pandas as pd

from simulado.agente import ConfigTreino, erro_medio, escolher_acao, politica_aleatoria, treinar
from simulado.ambiente import Simulado, regra_perto_do_nivel
from simulado.config import AREAS, ARQUIVO_AGENTES, ARQUIVO_BANCO, ARQUIVO_RESULTADOS, ORDEM_AREAS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--avaliar", action="store_true", help="avalia os agentes salvos sem treinar de novo")
    parser.add_argument("--episodios", type=int, default=ConfigTreino.episodios, help="alunos simulados no treino")
    args = parser.parse_args()

    banco = pd.read_csv(ARQUIVO_BANCO)
    tabelas = dict(np.load(ARQUIVO_AGENTES)) if args.avaliar else {}
    linhas = []

    print(f"{'Área':<22}{'Aleatória':>12}{'Regra':>12}{'Agente':>12}{'Tempo':>9}")
    for area in ORDEM_AREAS:
        inicio = time.time()
        sim = Simulado(banco, area)
        if not args.avaliar:
            tabelas[area] = treinar(sim, ConfigTreino(episodios=args.episodios))
        tabela = tabelas[area]
        linha = {
            "area": area,
            "aleatoria": erro_medio(sim, politica_aleatoria),
            "regra": erro_medio(sim, regra_perto_do_nivel),
            "agente": erro_medio(sim, lambda s, t=tabela: escolher_acao(t, s)),
        }
        linhas.append(linha)
        print(
            f"{AREAS[area]:<22}{linha['aleatoria']:>12.1f}{linha['regra']:>12.1f}{linha['agente']:>12.1f}"
            f"{time.time() - inicio:>8.0f}s",
            flush=True,
        )

    if not args.avaliar:
        np.savez(ARQUIVO_AGENTES, **tabelas)
    pd.DataFrame(linhas).round(2).to_csv(ARQUIVO_RESULTADOS, index=False)
    print(f"\nResultados salvos em {ARQUIVO_RESULTADOS.relative_to(ARQUIVO_RESULTADOS.parents[1])}")


if __name__ == "__main__":
    main()
