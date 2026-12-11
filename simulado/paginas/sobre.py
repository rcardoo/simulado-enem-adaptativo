"""Página "Sobre o projeto": objetivo, método, dados, resultados e limitações."""

import pandas as pd
import streamlit as st

from simulado.config import AREAS, ARQUIVO_BANCO, ARQUIVO_RESULTADOS, AUTOR, ORDEM_AREAS, URL_AUTOR

COLUNAS_RESULTADOS = {
    "aleatoria": "Escolha aleatória",
    "regra": 'Regra "perto do nível"',
    "agente": "Agente (Q-learning)",
}


def _tabela_resultados() -> pd.DataFrame:
    resultados = pd.read_csv(ARQUIVO_RESULTADOS).set_index("area").loc[ORDEM_AREAS]
    resultados.index = resultados.index.map(AREAS)
    resultados.index.name = "Área"
    resultados = resultados.rename(columns=COLUNAS_RESULTADOS)
    return resultados.map(lambda valor: f"{valor:.1f} pts".replace(".", ","))


def pagina_sobre() -> None:
    st.title("ℹ️ Sobre o projeto")
    st.info(
        "Este é um **projeto de estudo** feito para a disciplina de **Aprendizado de Máquina por Reforço**. "
        "Ele não tem ligação com o INEP nem com o MEC, e a nota mostrada é uma **estimativa**, não a nota "
        "oficial do ENEM.",
        icon="🎓",
    )

    st.markdown("""
**Em uma frase:** é um simulado do ENEM em que um agente de inteligência artificial escolhe, depois de cada
resposta, a dificuldade da próxima questão. O objetivo é descobrir o nível do aluno com o menor erro possível.
No final, o aluno recebe um relatório em PDF com a nota estimada e os assuntos para revisar, para estudar
sozinho ou enviar ao professor.
""")

    st.header("Como o simulado funciona")
    st.markdown("""
1. O aluno escolhe **uma área (45 questões)** ou o **ENEM completo (180 questões)**.
2. A cada questão respondida, o app **atualiza a estimativa do nível** do aluno.
3. O **agente** olha essa estimativa e quantas questões faltam, e escolhe a dificuldade da próxima questão:
   muito fácil, fácil, média, difícil ou muito difícil.
4. O app sorteia uma questão ainda não usada com essa dificuldade.
5. No final, aparecem a **nota estimada**, uma **faixa provável** e as **habilidades do ENEM** em que o aluno
   mais errou. Tudo isso pode ser baixado em **PDF**.
""")
    st.markdown("""
**Por que não mostrar só questões difíceis, ou só médias?** Uma questão diz muito sobre o aluno quando a
dificuldade dela está **perto do nível dele**. Se ela é fácil demais, todo mundo acerta. Se é difícil demais,
todo mundo erra. Nos dois casos, a resposta quase não ensina nada sobre o aluno. Escolher bem a próxima questão
faz a nota ficar precisa com menos questões. Esse é o mesmo princípio das provas adaptativas de verdade.
""")

    st.header("O que é Aprendizado por Reforço")
    st.markdown("""
No **Aprendizado por Reforço** (em inglês, *Reinforcement Learning*), um **agente** aprende **tentando**.
Ele toma uma decisão, vê o que aconteceu, recebe uma **recompensa** (um número que diz se foi bom ou ruim)
e, depois de muitas tentativas, descobre qual decisão dá mais recompensa em cada situação.
Ninguém diz a ele qual é a resposta certa.

Este problema serve para Aprendizado por Reforço porque **a decisão de agora muda o que acontece depois**.
A questão escolhida agora muda a estimativa do nível, e a estimativa muda as próximas escolhas.

Todo problema desse tipo é descrito por três peças (o chamado **MDP**, Processo de Decisão de Markov).
Neste projeto, elas ficaram assim:
""")
    st.table(
        pd.DataFrame(
            {
                "Peça": ["Estado (o que o agente vê)", "Ação (o que ele decide)", "Recompensa (como ele é avaliado)"],
                "Neste projeto": [
                    "O nível estimado do aluno até agora (10 faixas) e quantas questões faltam",
                    "A dificuldade da próxima questão: muito fácil, fácil, média, difícil ou muito difícil",
                    "O quanto a estimativa chegou mais perto do nível verdadeiro do aluno. Ao final do simulado, "
                    'isso soma exatamente "erro no começo − erro no final"',
                ],
            }
        ).set_index("Peça")
    )

    st.header("De onde vêm os dados")
    st.markdown("""
O projeto junta **três fontes públicas**:

| O quê | Fonte | Licença |
|---|---|---|
| Texto das questões e alternativas (ENEM 2022 e 2023) | [maritaca-ai/enem](https://huggingface.co/datasets/maritaca-ai/enem), Hugging Face | Apache-2.0 |
| Dificuldade oficial de cada questão (parâmetros da TRI) | Microdados do ENEM, [INEP](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem), cópia no [Zenodo](https://zenodo.org/records/18801899) | CC-BY-4.0 |
| Nome das habilidades H1 a H30 de cada área | [Matriz de Referência do ENEM](https://download.inep.gov.br/enem/outros_documentos/enem_matriz_de_referencia_v1.pdf), INEP | documento público |
""")
    st.markdown("""
**Como o texto foi ligado à dificuldade.** As duas fontes não usam o mesmo código para as questões. O texto vem
numerado de 1 a 180, e a tabela do INEP traz, para cada caderno (azul, amarelo, rosa...), a posição e o
gabarito de cada questão. Para cada área, o projeto procurou o caderno em que **o gabarito, posição a posição,
bate com o do texto**. Ele bateu em **98% a 100%** das questões. Foram descartadas as questões anuladas pelo
INEP, as sem dificuldade divulgada e as poucas em que o gabarito não bateu.

As questões com imagem aparecem com a **descrição da imagem em texto**, a mesma usada na prova adaptada para
pessoas com deficiência visual. Em língua estrangeira, foram usadas as questões de inglês.
""")
    banco = pd.read_csv(ARQUIVO_BANCO)
    contagem = (
        banco.groupby("area")
        .agg(
            Questões=("id", "size"),
            **{"Mais fácil (b)": ("b", "min"), "Média (b)": ("b", "median"), "Mais difícil (b)": ("b", "max")},
        )
        .round(2)
    )
    contagem.index = contagem.index.map(AREAS)
    contagem.index.name = "Área"
    st.markdown(f"**Banco final: {len(banco)} questões.**")
    contagem = contagem.loc[[AREAS[area] for area in ORDEM_AREAS]]
    st.table(
        contagem.style.format(
            lambda v: f"{v:.2f}".replace(".", ","), subset=["Mais fácil (b)", "Média (b)", "Mais difícil (b)"]
        )
    )
    st.caption(
        'O "b" é a dificuldade na escala da TRI: 0 corresponde à nota 500, e cada ponto a mais '
        "corresponde a 100 pontos na nota."
    )

    st.header("Como a nota é calculada (TRI)")
    st.markdown("""
O ENEM não conta acertos. Ele usa a **Teoria de Resposta ao Item (TRI)**, e este projeto usa o mesmo modelo.
Cada questão tem três números publicados pelo INEP:

- **a**: o quanto a questão separa quem sabe de quem não sabe;
- **b**: a dificuldade;
- **c**: a chance de acertar no chute.

A chance de um aluno de nível **θ** (teta) acertar a questão é:
""")
    st.latex(r"P(\text{acerto}) = c + \frac{1 - c}{1 + e^{-1{,}7\,a\,(\theta - b)}}")
    st.markdown("""
Depois de cada resposta, o app atualiza **o quanto cada nível possível é provável** para aquele aluno
(estimativa chamada **EAP**). O nível estimado vira nota por **nota ≈ 500 + 100 · θ**. A faixa provável que
aparece no relatório mostra a incerteza que sobrou.
""")

    st.header("Como o agente foi treinado")
    st.markdown("""
Não dá para treinar com alunos de verdade: seriam necessários milhares de simulados. Então o agente treinou com
**alunos simulados**. Cada um tem um **nível secreto**, sorteado como acontece numa turma
real, em que a maioria está perto da média. Ele acerta ou erra cada questão com a probabilidade da fórmula
da TRI acima.

O algoritmo é o **Q-learning**. O agente guarda uma **tabela** com uma linha para cada situação e uma coluna para
cada dificuldade. Cada célula responde: *"nesta situação, escolhendo esta dificuldade, quanto de recompensa eu
espero ganhar daqui até o fim?"*. Depois de cada questão, ele corrige a célula usada:
""")
    st.latex(r"Q(s,a) \leftarrow Q(s,a) + \alpha\,\big[\,r + \gamma \max_{a'} Q(s',a') - Q(s,a)\,\big]")
    st.table(
        pd.DataFrame(
            {
                "Escolha": [
                    "Alunos simulados no treino",
                    "Exploração (ε)",
                    "Taxa de aprendizado (α)",
                    "Desconto (γ)",
                    "Agentes",
                ],
                "Valor": [
                    "20.000 por área",
                    "Começa em 100% (só sorteia) e cai até 5%. Assim ele experimenta tudo no começo e depois usa o que aprendeu",
                    "1/n: cada célula vira a média de todas as vezes em que aquela situação apareceu",
                    "1: o simulado tem fim, e só importa o erro no final",
                    "Um por área, porque as provas têm dificuldades bem diferentes",
                ],
            }
        ).set_index("Escolha")
    )
    st.caption(
        "Quando o aluno cai numa situação que o agente nunca viu no treino, o app usa a regra "
        '"perto do nível" no lugar dele.'
    )

    st.header("Resultados")
    st.markdown("""
O teste usou **2.000 alunos simulados novos**, que o agente nunca tinha visto. O agente foi comparado com duas
estratégias simples: escolher a dificuldade ao acaso e a **regra clássica "perto do nível"**, que escolhe a
dificuldade mais próxima do nível estimado. O número é **quantos pontos, em média, a nota estimada erra a nota
verdadeira** num simulado de 45 questões. **Quanto menor, melhor.**
""")
    st.table(_tabela_resultados())
    st.markdown("""
**O que isso mostra:**
- O agente ficou **bem melhor que a escolha aleatória** em todas as áreas.
- Ele **empatou com a regra clássica**, perdendo por menos de 1 ponto, numa nota que vai até cerca de 1.000.
  Ninguém ensinou essa regra a ele: ele chegou a ela **sozinho, só pela recompensa**.
- A regra clássica já é quase a melhor possível para esse tipo de prova, então sobra pouco espaço para ganhar dela.
- **Matemática e Natureza erram mais** porque essas provas quase não têm questões fáceis, o que dificulta medir
  bem os alunos de nível mais baixo.
""")

    st.header("Como o projeto foi construído")
    st.markdown("""
O projeto seguiu **7 etapas**, comuns a qualquer projeto de Aprendizado por Reforço:

1. **Definir o problema e o resultado final:** um simulado adaptativo que entrega um relatório em PDF.
2. **Verificar se é um problema de Aprendizado por Reforço:** sim, porque a questão escolhida agora muda as próximas escolhas.
3. **Descrever o MDP no papel:** estado, ação e recompensa (tabela acima).
4. **Construir o ambiente:** juntar os dados, criar o aluno simulado e o simulado em código.
5. **Treinar:** Q-learning com 20.000 alunos simulados por área.
6. **Testar e comparar:** em alunos novos, contra estratégias simples.
7. **Entregar:** este app e o relatório em PDF.
""")
    with st.expander("Arquivos do código"):
        st.markdown("""
| Arquivo | O que faz |
|---|---|
| `simulado/dados.py` | baixa as fontes públicas, liga o texto de cada questão à dificuldade oficial e extrai as habilidades |
| `simulado/tri.py` | modelo da TRI e estimativa do nível do aluno |
| `simulado/ambiente.py` | o simulado como ambiente de Aprendizado por Reforço: estado, ação e recompensa |
| `simulado/agente.py` | Q-learning e avaliação das estratégias |
| `simulado/treino.py` | treina e avalia os agentes |
| `simulado/relatorio.py` | resultado por área e relatório em PDF |
| `app.py`, `simulado/paginas/` | o app e suas páginas |
""")

    st.header("Limitações")
    st.markdown("""
- **Banco pequeno:** cerca de 88 questões por área. O simulado de 45 usa metade delas, então o agente tem
  pouca liberdade de escolha, e simulados diferentes repetem muitas questões.
- **Só 2022 e 2023:** o INEP divulgou a dificuldade de anos anteriores, mas o texto das questões só estava
  disponível, já organizado, para esses anos.
- **Treino com alunos simulados:** alunos reais se cansam, chutam e têm dias ruins. O modelo assume que cada
  um responde de acordo com o seu nível.
- **Situações raras:** em situações que viu poucas vezes no treino, o agente às vezes faz escolhas estranhas.
- **Nota estimada:** a nota usa o modelo do INEP, mas não é a nota oficial. Ela serve para orientar os estudos.
""")

    st.header("Autor")
    st.markdown(
        f"Projeto desenvolvido por **[{AUTOR}]({URL_AUTOR})**. O código está disponível no GitHub sob a licença MIT."
    )
