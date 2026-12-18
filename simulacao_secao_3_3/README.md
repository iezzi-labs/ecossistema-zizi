# Pacote Computacional Reprodutível — Núcleo Zizi (Seção 3.3 / Bloco 5)

Este diretório reúne os artefatos determinísticos para reconstrução independente das **Equações (1)–(12)** do preprint *Ecossistema IEZZI.IA (Núcleo Zizi)*, incluindo a formalização da vedação pós-prazo na Equação (7) ($x_{i,t} = 0$ para $t > D_i$) e a suíte automatizada de **9 testes de integridade e estresse**.

## Estrutura dos arquivos

| Arquivo | Finalidade |
| :--- | :--- |
| `nucleo_zizi_solver.py` | Implementação determinística do Vetor Colisão (Eqs. 1, 2, 2a, 2b) e da Programação Linear externa (Eqs. 3–7), com suporte nativo a **CVXPY + HiGHS** e verificação cruzada via **SciPy/HiGHS**. |
| `cenarios_secao_3_3.json` | Entradas declaradas, pesos, tetos, demandas, disponibilidades e resultados esperados dos cenários da Seção 3.3. |
| `test_nucleo_zizi.py` | Suíte automatizada com os **9 testes** de verificação e estresse (Bloco 5.3). |
| `simular_secao_3_3.ipynb` | Notebook executável de ponta a ponta. |
| `auditoria_secao_3_3.json` | Registro JSON da última execução auditada (versões do ambiente, status do solver, alocações, déficits e restrições ativas). |
| `requirements.txt` | Dependências versionadas para execução em ambiente limpo. |

## Reprodução em ambiente limpo

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Reconstruir auditoria_secao_3_3.json com CVXPY + HiGHS
python nucleo_zizi_solver.py

# 2. Executar a suíte completa de 9 testes
python -m unittest -v test_nucleo_zizi.py
```

## Resultados esperados (Seção 3.3)

* **Etapa A — Cenário-base:** $J_0 = 0{,}400$; $J(I^*) = 0{,}1875 \le \tau = 0{,}20$; $\rho(I^*) = [0{,}10;\;0{,}15;\;0{,}00;\;0{,}50]^T$ (passa à Etapa B com alerta de saturação material em $\rho_4 = \theta_4 = 0{,}50$).
* **Etapa A — Teste de Estresse 1 (Bloqueio puramente dimensional, Eq. 11a):** $J_{\text{dim}}(I^*) = 0{,}1750 \le \tau$, mas $\rho_4(I^*) = 0{,}55 > \theta_4 = 0{,}50 \Rightarrow$ aciona Micro-Bloco de 15 Minutos.
* **Etapa A — Teste de Estresse 2 (Duplo bloqueio por exaustão aguda, Eq. 11b):** $J^*_{\text{estresse}} = 0{,}2750 > \tau$ e $\rho_4(I^*) = 0{,}65 > \theta_4 = 0{,}50 \Rightarrow$ aciona Micro-Bloco de 15 Minutos.
* **Etapa B — Programação Linear Externa (Eqs. 3–7, Eq. 12):** $Z^* = 6{,}5$; $x_{1,1}=1{,}5\text{ h},\;x_{1,2}=1{,}5\text{ h},\;x_{1,3}=0{,}0\text{ h}$; $x_{2,3}=2{,}0\text{ h}$; $x_{3,3}=0{,}5\text{ h}$; déficits $s_1=1{,}0\text{ h}$ e $s_3=1{,}5\text{ h}$; restrições ativas $B_1, B_2$ (esforço) e $A_3$ (tempo líquido).

## Licença

Público para auditoria acadêmica. Todos os direitos reservados (© 2026 Rodrigo Iezzi), com exceção para execução local na verificação acadêmica (sem redistribuição ou uso comercial).
