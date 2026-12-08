# Validação da previsão de campeão

Gerado por `python scripts/avaliar_modelo.py`.

Peso da força inicial escolhido em 2007–2018; desempenho medido em 2019–2026 (8 campeões).

Brier e log-loss: menor é melhor. `p_campeao` é a probabilidade média dada a quem acabou campeão.

| rodada | método | Brier | log-loss | p_campeao |
| --- | --- | --- | --- | --- |
| 5 | modelo | 0.786 | 1.621 | 28% |
| 5 | posição | 0.989 | 3.233 | 8% |
| 5 | uniforme | 0.950 | 2.996 | 5% |
| 10 | modelo | 0.701 | 1.229 | 34% |
| 10 | posição | 1.024 | 3.421 | 10% |
| 10 | uniforme | 0.950 | 2.996 | 5% |
| 19 | modelo | 0.431 | 0.731 | 54% |
| 19 | posição | 0.578 | 1.296 | 39% |
| 19 | uniforme | 0.950 | 2.996 | 5% |
| 28 | modelo | 0.537 | 0.982 | 58% |
| 28 | posição | 0.627 | 2.057 | 45% |
| 28 | uniforme | 0.950 | 2.996 | 5% |
| 34 | modelo | 0.212 | 0.343 | 75% |
| 34 | posição | 0.246 | 0.821 | 69% |
| 34 | uniforme | 0.950 | 2.996 | 5% |
| todas | modelo | 0.534 | 0.982 | 50% |
| todas | posição | 0.693 | 2.166 | 34% |
| todas | uniforme | 0.950 | 2.996 | 5% |

## Limitações

- São só 8 temporadas de teste: diferenças pequenas entre métodos não são conclusivas.
- Usa apenas gols; não considera elenco, lesões, técnico, calendário paralelo nem punições.
- Forças fixas durante a simulação: a incerteza real é maior que a mostrada.
- Desempenho passado não garante desempenho em temporadas futuras.
