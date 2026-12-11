# Simulado ENEM adaptativo

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Streamlit](https://img.shields.io/badge/app-Streamlit-ff4b4b)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Simulado do ENEM com questões reais em que um agente de **Aprendizado por Reforço** (Q-learning) escolhe a
dificuldade de cada questão a partir das respostas anteriores. No final, o aluno recebe a nota estimada, a faixa
provável e as habilidades da Matriz de Referência em que mais errou, além de um relatório em PDF.

> Projeto de estudo da disciplina de Aprendizado de Máquina por Reforço. Não tem ligação com o INEP nem com
> o MEC, e a nota é uma estimativa, não a nota oficial do ENEM.

<p align="center">
  <img src="docs/simulado.jpg" alt="Tela de uma questão do simulado" width="340">
  &nbsp;&nbsp;
  <img src="docs/relatorio.png" alt="Página de uma área no relatório em PDF" width="420">
</p>

## Funcionalidades

- Simulado de **uma área (45 questões)** ou do **ENEM completo (180 questões)**, com 351 questões das provas de 2022 e 2023.
- Escolha adaptativa da dificuldade por um agente de Q-learning treinado para cada área.
- Nota estimada com o mesmo modelo da TRI usado pelo INEP, com faixa de incerteza.
- Habilidades para revisar, com o nome oficial de cada habilidade da Matriz de Referência.
- Relatório em PDF com resumo, régua de notas e lista das questões erradas.
- Página "Sobre o projeto" com a metodologia, os dados e os resultados.

## Como funciona

O simulado é modelado como um Processo de Decisão de Markov (MDP):

| Elemento | Definição |
|---|---|
| Estado | Nível estimado do aluno (10 faixas) combinado com o número de questões restantes |
| Ação | Dificuldade da próxima questão, em 5 níveis definidos pelos quintis do parâmetro `b` da área |
| Recompensa | Redução do erro quadrático entre o nível estimado e o nível verdadeiro; a soma no episódio é o erro inicial menos o erro final |

A probabilidade de acerto segue o modelo logístico de três parâmetros da TRI:

```text
P(acerto | θ) = c + (1 − c) / (1 + exp(−1,7 · a · (θ − b)))
```

O nível do aluno é estimado pela média a posteriori (EAP) e convertido para a escala do ENEM por
`nota ≈ 500 + 100 · θ`.

O agente é treinado com **alunos simulados**: cada um tem um nível sorteado de uma normal padrão e responde de
acordo com a fórmula acima. São 20.000 alunos por área, com exploração ε-gulosa de 1,0 a 0,05, taxa de
aprendizado 1/n e γ = 1. Em estados que o agente nunca visitou no treino, o app usa a regra de referência.

## Resultados

Erro absoluto médio da nota estimada, em pontos da escala do ENEM, em 2.000 alunos simulados que não foram usados
no treino (simulados de 45 questões; quanto menor, melhor):

| Área | Escolha aleatória | Regra "perto do nível" | Agente (Q-learning) |
|---|---:|---:|---:|
| Linguagens | 20,9 | 15,5 | 15,7 |
| Ciências Humanas | 23,8 | 17,5 | 18,1 |
| Ciências da Natureza | 33,8 | 25,2 | 25,6 |
| Matemática | 41,2 | 31,9 | 32,8 |

O agente supera com folga a escolha aleatória e fica praticamente empatado com a regra clássica de escolher a
dificuldade mais próxima do nível estimado, que é a estratégia usada em testes adaptativos. Ele chega a essa
estratégia apenas pela recompensa, sem que a regra seja programada. Matemática e Ciências da Natureza têm erro
maior porque essas provas têm poucas questões fáceis.

## Instalação

Requer Python 3.11 ou mais recente.

```bash
git clone https://github.com/rcardoo/simulado-enem-adaptativo.git
cd simulado-enem-adaptativo
python -m venv .venv
source .venv/bin/activate      # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
streamlit run app.py
```

O banco de questões, as habilidades e os agentes treinados já vêm em `data/`, então o app funciona sem nenhum
passo extra.

### Reproduzir os dados e o treino

```bash
python -m simulado.dados               # baixa as fontes públicas e gera data/banco.csv e data/habilidades.csv
python -m simulado.treino              # treina os agentes e gera data/agentes.npz e data/resultados.csv
python -m simulado.treino --avaliar    # apenas avalia os agentes salvos
```

### Testes

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

## Estrutura do projeto

```text
.
├── app.py                    ponto de entrada do Streamlit
├── simulado/
│   ├── config.py             caminhos e constantes
│   ├── dados.py              download das fontes e montagem do banco de questões
│   ├── tri.py                modelo da TRI e estimativa do nível
│   ├── ambiente.py           ambiente do simulado (estado, ação, recompensa)
│   ├── agente.py             Q-learning e avaliação de políticas
│   ├── treino.py             treino e avaliação por linha de comando
│   ├── relatorio.py          resultado por área e relatório em PDF
│   └── paginas/              páginas do app (simulado e sobre)
├── data/                     banco de questões, habilidades, agentes e resultados
├── tests/                    testes automatizados
└── docs/                     imagens e relatório de exemplo
```

## Dados

| Conteúdo | Fonte | Licença |
|---|---|---|
| Texto das questões e alternativas | [maritaca-ai/enem](https://huggingface.co/datasets/maritaca-ai/enem) (Hugging Face) | Apache-2.0 |
| Parâmetros da TRI de cada item | [Microdados do ENEM](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem) (INEP), cópia no [Zenodo](https://zenodo.org/records/18801899) | CC-BY-4.0 |
| Nomes das habilidades | [Matriz de Referência do ENEM](https://download.inep.gov.br/enem/outros_documentos/enem_matriz_de_referencia_v1.pdf) (INEP) | Documento público |

As duas primeiras fontes não compartilham um identificador de questão. A ligação é feita escolhendo, para cada
área, o caderno oficial cujo gabarito coincide posição a posição com o do texto (98% a 100% de concordância).
Questões anuladas, sem parâmetros divulgados ou com gabarito divergente são descartadas. Questões com imagem usam
a descrição textual da prova adaptada, e a língua estrangeira considerada é o inglês.

## Limitações

- O banco tem cerca de 88 questões por área, então simulados diferentes repetem muitas questões.
- Apenas as provas de 2022 e 2023 têm texto e parâmetros disponíveis em formato estruturado.
- O treino usa alunos simulados, que não se cansam nem chutam de forma estratégica.
- Em estados raros, o agente pode escolher dificuldades pouco intuitivas.
- A nota é uma estimativa e não substitui a nota oficial do ENEM.

## Autor

Desenvolvido por **[rcardoo](https://github.com/rcardoo)**.

## Licença

Código distribuído sob a [licença MIT](LICENSE). Os dados mantêm as licenças das fontes originais listadas acima.
