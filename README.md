# Desafio de Dados – Liven: **Análise do Brasileirão** ⚽

## Visão Geral do Projeto 📝

Este projeto aplica **Data Science** ao Campeonato Brasileiro (Série A, 2003–2026) para descobrir quais fatores acompanham o resultado das partidas.

| Pergunta | Critério | Vitória | Empate | Derrota | Jogos |
| --- | --- | --- | --- | --- | --- |
| **Jogar em casa ajuda?** | Mandante | 49,6 % | 26,4 % | 24,0 % | 9.545 |
| **Posse de bola?** | Mais posse | 33,0 % | 26,8 % | 40,3 % | 4.314 |
| **Volume de finalizações?** | Mais chutes | 42,2 % | 26,9 % | 30,9 % | 4.173 |
| **Finalizações no alvo?** | Mais chutes no alvo | 54,0 % | 27,1 % | 18,9 % | 2.672 |
| **Perfil de contra-ataque?** | Menos posse e mais chutes | 51,2 % | 26,0 % | 22,8 % | 1.302 |

Cada linha usa as partidas que têm aquele dado, então os denominadores diferem. Só nos 3.008 jogos que têm os três dados, os números são parecidos (contra-ataque cai para 48,5 %).

> São **associações, não causas**: o placar muda a forma de jogar, e quase todo gol já conta como chute no alvo.

Os números diferem das primeiras versões do projeto, que descartavam sem querer todas as partidas 0x0 e por isso subestimavam os empates.

---

## Como Rodar 🚀

Python 3.14 (versão usada nos testes).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt        # só o dashboard
streamlit run dashboard.py             # abre em http://localhost:8501
```

Para o notebook e os testes:

```bash
pip install -r requirements-dev.txt
pytest
jupyter lab Challenge_Liven.ipynb
```

Para reconstruir a tabela de partidas:

```bash
python scripts/build_dataset.py              # usa os arquivos de data/raw/
python scripts/build_dataset.py --atualizar  # baixa de novo os resultados do football-data
```

---

## Dashboard Interativo (Streamlit) 🖥️

O menu lateral tem quatro seções, e os filtros de **temporada** e **time** valem para todas (o filtro de time só lista quem jogou no ano escolhido).

| Seção | O que mostra |
| --- | --- |
| Visão geral | O que acompanha a vitória; com um time escolhido, a história dele |
| Classificação por rodada | Controle deslizante, tabela daquele momento, evolução das posições e dos pontos |
| Previsão de campeão | Probabilidade de título prevista em cada rodada, separada da tabela real |
| Análises | Critérios na mesma amostra, ano a ano com intervalo de 95 %, cobertura dos dados |

**Modo escuro:** o app segue o tema do sistema. Para escolher, use o menu no canto superior direito (⋮) e marque **Light**, **Dark** ou **System**.

![Visão geral do dashboard](docs/dashboard.png)

### Rodada e jogos adiados

A "rodada N" é um instante: a data em que o grosso daquela rodada terminou. Jogos adiados só contam quando foram disputados, para a tabela e a previsão não usarem o futuro.

### Previsão de campeão

Gols de Poisson (força de ataque e defesa) e 10.000 simulações dos jogos que faltam. O parâmetro foi ajustado em 2007–2018 e testado em 2019–2026: probabilidade média dada ao campeão de 50 %, contra 34 % de uma regra que olha só a posição na tabela. São apenas 8 temporadas de teste. Detalhes em [`docs/modelo.md`](docs/modelo.md).

```bash
python scripts/avaliar_modelo.py   # refaz a validação (alguns minutos)
```

---

## Arquitetura 🏗️

```text
data/raw/ ──► scripts/build_dataset.py ──► data/processed/partidas.parquet
                                                     │
                  carga ──► analise / rodadas / previsao ──► graficos, componentes ──► paginas/
```

```text
.
├── dashboard.py              # menu e filtros
├── paginas/                  # uma página por seção do menu
├── Challenge_Liven.ipynb     # análise comentada
├── scripts/
│   ├── build_dataset.py      # baixa as fontes, valida e gera a tabela e docs/qualidade.md
│   └── avaliar_modelo.py     # validação temporal da previsão
├── src/brasileirao/
│   ├── dados.py, times.py    # leitura, limpeza e junção das fontes
│   ├── carga.py              # leitura e validação da tabela final
│   ├── qualidade.py          # cobertura e avisos
│   ├── analise.py            # regras de análise
│   ├── rodadas.py            # classificação rodada a rodada
│   ├── previsao.py           # probabilidade de título
│   ├── graficos.py, componentes.py, estilo.css, escudos.py, tela.py
│   └── caminhos.py
├── tests/
└── data/ raw/ e processed/
```

---

## Dados 🗂️

| Fonte | O que fornece |
| --- | --- |
| [adaoduque/Brasileirao_Dataset](https://github.com/adaoduque/Brasileirao_Dataset) (commit `15f027c`) | Resultados 2003–2011; estatísticas 2014–2023 e 2025 |
| [football-data.co.uk](https://www.football-data.co.uk/brazil.php) | Resultados 2012–2026 (horário convertido de Londres para Brasília) |
| [leeofernandes1980/brasileirao-dataset](https://github.com/leeofernandes1980/brasileirao-dataset) (dados do Sofascore) | Posse, chutes, faltas, cartões, impedimentos e escanteios de 2024 e do 1º turno de 2026. Cartão vermelho omitido pela fonte é contado pela lista de cartões do jogo |

Os créditos são dos autores e provedores originais. Os dois repositórios do GitHub não declaram licença, e os termos de uso do football-data e do Sofascore não foram verificados: confira antes de redistribuir ou usar comercialmente.

**Limitações** (detalhes em [`docs/qualidade.md`](docs/qualidade.md))

* Estatísticas de 2026 só até a rodada 19; 2014 tem apenas 16 partidas com estatísticas.
* Sem chutes no alvo antes de 2017, nem em 2024 e 2026.
* 2024 e 2026 vêm de outro provedor: em 2025, onde dá para comparar, o mesmo time aparece com mais posse em 88 % dos jogos e os chutes diferem em cerca de 2.
* A classificação é calculada pelos placares e não aplica punições do STJD.
* Dado não coletado fica nulo; nenhuma partida válida é descartada por falta de estatística.

Arquivos que o código não usa, mantidos no repositório: `data/raw/campeonato-brasileiro-gols.csv` e `campeonato-brasileiro-cartoes.csv` (para análises futuras) e `Brasileirao_Dataset/partidas_com_estatisticas_completas.csv` (tabela da primeira versão).

---

## Próximos Passos 🔮

* Incluir métricas de **xG (Expected Goals)**.
* Analisar gols contra (há algum padrão entre eles?)
* Prever o resultado de cada partida e comparar com as odds do football-data.

*"⁠Eu perdoarei os jogadores se eles não puderem fazer algo direito, mas não perdoarei se eles não tentarem para valer." (Pep Guardiola) ⚽📈*
