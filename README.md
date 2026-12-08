# Desafio de Dados – Liven: **Análise do Brasileirão** ⚽

## Visão Geral do Projeto 📝

Este projeto aplica **Data Science** ao Campeonato Brasileiro (Série A, 2003–2026) para descobrir quais fatores acompanham o resultado das partidas.

| Pergunta | Critério | Vitória | Empate | Derrota | Jogos |
| --- | --- | --- | --- | --- | --- |
| **Jogar em casa ajuda?** | Mandante | 49,6 % | 26,4 % | 24,0 % | 9.545 |
| **Posse de bola decide?** | Mais posse | 33,0 % | 26,7 % | 40,3 % | 3.768 |
| **Volume de finalizações?** | Mais chutes | 42,0 % | 26,9 % | 31,0 % | 3.627 |
| **Qualidade das finalizações?** | Mais chutes no alvo | 54,0 % | 27,1 % | 18,9 % | 2.672 |
| **Contra-ataque funciona?** | Menos posse e mais chutes | 50,6 % | 26,4 % | 23,0 % | 1.147 |

> **Insight:** chutar no alvo é o critério mais associado à vitória; só ter a bola, não. São associações, não relações de causa: o placar também muda a forma de jogar.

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

Filtros por **temporada** e **time**; mando de campo (inclusive ano a ano), classificação da temporada e o resultado quando o time superou o adversário em posse, chutes, chutes no alvo ou no perfil de contra-ataque.

![Visão geral do dashboard](docs/dashboard.png)

---

## Arquitetura 🏗️

```text
data/raw/ ──► scripts/build_dataset.py ──► data/processed/partidas.parquet
                                                     │
                                   carga ──► analise ──► graficos ──► dashboard.py / notebook
```

```text
.
├── dashboard.py              # interface Streamlit
├── Challenge_Liven.ipynb     # análise comentada
├── scripts/build_dataset.py  # baixa as fontes e gera a tabela
├── src/brasileirao/
│   ├── caminhos.py           # onde os dados ficam
│   ├── times.py              # nomes canônicos dos clubes
│   ├── dados.py              # leitura e limpeza das fontes
│   ├── carga.py              # leitura e validação da tabela final
│   ├── analise.py            # regras de análise e o filtro (Recorte)
│   ├── graficos.py           # figuras Plotly
│   └── escudos.py            # endereços dos escudos
├── tests/
└── data/
    ├── raw/                  # fontes originais
    └── processed/            # tabela final (versionada)
```

---

## Dados 🗂️

| Fonte | O que fornece |
| --- | --- |
| [adaoduque/Brasileirao_Dataset](https://github.com/adaoduque/Brasileirao_Dataset) (commit `15f027c`) | Resultados 2003–2011, estatísticas 2015–2023 e 2025 |
| [football-data.co.uk](https://www.football-data.co.uk/brazil.php) | Resultados 2012–2026 |

Os créditos dos dados são dos autores originais. O repositório do adaoduque não declara licença.

**Limitações**

* 2024 e 2026 têm apenas placares.
* Chutes no alvo só a partir de 2017.
* A classificação é calculada pelos placares e não aplica punições do STJD.
* Dado não coletado fica nulo, e cada análise usa só as partidas que têm o que ela precisa.

Arquivos que o código atual não usa, mantidos no repositório: `data/raw/campeonato-brasileiro-gols.csv` e `campeonato-brasileiro-cartoes.csv` (para análises futuras) e `Brasileirao_Dataset/partidas_com_estatisticas_completas.csv` (tabela gerada pela primeira versão).

---

## Próximos Passos 🔮

* Incluir métricas de **xG (Expected Goals)**.
* Analisar gols contra (há algum padrão entre eles?)
* Treinar modelo de classificação para prever resultado (as odds do football-data servem de referência).

*"⁠Eu perdoarei os jogadores se eles não puderem fazer algo direito, mas não perdoarei se eles não tentarem para valer." (Pep Guardiola) ⚽📈*
