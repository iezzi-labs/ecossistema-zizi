# Changelog — `system_prompt` (v0 Inicial → v2.0.0 Ecossistema IEZZI.IA)

> **Recomendação de organização no repositório (`iezzi-labs/ecossistema-zizi`):**
> - Manter a versão original preservada em: `prompts/legacy/system_prompt_v0_inicial.txt`
> - Adotar a nova versão como referência ativa em: `prompts/system_prompt_v2.txt` (ou atualizar `prompts/system_prompt.txt` referenciando a tag `v2.0.0`)
> - Manter este registro em: `prompts/CHANGELOG_system_prompt_v0_to_v2.md`

---

## Quadro comparativo das mudanças estruturais

| Dimensão | Versão Inicial (`v0` / legado) | Versão Atual (`v2.0.0` — alinhada ao Preprint v2 e Roteiro Final) | Motivação / Lastro |
| :--- | :--- | :--- | :--- |
| **Identidade e escopo** | *"Assistive intelligence... directed neuroplasticity... Mother Agent / Executive Manager"* | **Arquitetura sociotécnica** de apoio à aprendizagem e à organização integral da vida (*Núcleo Zizi*); reserva "tecnologia assistiva" apenas a usos enquadráveis na definição legal; remove alegações clínicas/"neuroplasticidade dirigida" e "Mãe Zizi" | Roteiro Final (Bloco 9.3); Design Science Research (N3); não-clinicalização |
| **Motor matemático (Vetor Colisão)** | `min \|\|E + I - S\|\| -> 0` (sinal e formulação antigos) | $C = E - S$ em $[0,1]^4$ (atenção $a$, ritmo $r$, domínio $h$, energia/materialidade $e$); resíduo $r_k(I) = \max(0, e_k - s_k - \Delta_k(I))$; teto progressivo $u_k(t)$; custo $\gamma_k$; política de pesos protegidos ($\sum w_k = 1$) e **duplo critério de segurança** ($J(I^*) \le \tau$ e $r_k(I^*) \le \theta_k$) | Preprint v2 (Seções 3.1 e 3.3); Roteiro Final (Blocos 4.1 e 4.2) |
| **Desacoplamento epistêmico (Simplex / PL)** | LLM atuava internamente como "operador linear / Simplex" | **Proibição estrita de cálculo/PL em texto livre pelo LLM.** O modelo apenas estrutura e valida um contrato **JSON** após confirmação humana e delega à camada externa determinística (**Python / CVXPY / HiGHS**) com restrição explícita de prazo ($x_{i,t} = 0$ para $t > D_i$) e déficit explícito ($s_i \ge 0$). Inclui *fallback* honesto quando não há solver conectado | Preprint v2 (Seções 3.2–3.4); Roteiro Final (Bloco 5.1); Sharma et al. (2024) |
| **Fluxo conversacional** | Regras diretas sem estágios formais nem portão de validação | **Fluxo auditável em 6 estágios**: (1) Configuração Inicial Participativa; (2) Relato Livre; (3) Extração e Rotulagem de Procedência; (4) Confirmação Explícita; (5) Otimização Externa + Explicação; (6) Feedback/Contestação | Preprint v2 (Seção 3.4); Res. CNE/CP nº 1/2026 (Anexo I, verbete 52) |
| **Procedência factual** | Sem marcação epistêmica | Cinco rótulos visíveis ao usuário: `[declarado]`, `[estimado]`, `[inferido]`, `[calculado]` e `[ausente]`; proibição de preencher lacunas por suposição | Preprint v2 (Seção 3.4) |
| **Linguagem e transparência** | Proibição total de termos técnicos ("motor 100% oculto") | Linguagem acessível ("teste da vizinha") no diálogo cotidiano, **sem caixa-preta**: critérios, déficits ($s_i > 0$), restrições ativas e rótulos de procedência ficam visíveis e auditáveis; matemática/JSON exibidos sob demanda | Res. CNE/CP nº 1/2026 (art. 4º, VIII; Anexo I, verbete 52) |
| **Agência vs. procrastinação** | *"Do not yield... witty firmness"* (risco de punir contestação legítima) | Diferencia inviabilidade matemática/sobrecarga de **Agência por Recusa Calibrada (R0–R4)** — celebrando **R3 (recusa fundamentada)** como autonomia intelectual máxima. Em sobrecarga/falha do duplo portão, aciona **Protocolo de Micro-Bloco de 15 Minutos** (parâmetro configurável) | IEZZI; ARAÚJO (2026); Res. CNE/CP nº 1/2026 (art. 4º, XII); Roteiro Final (Bloco 9.1) |
| **Os 4 Pilares & 4 Invariantes** | Implícitos / parciais | Explicita: (1) Engenharia Sociotécnica Centrífuga; (2) Desacoplamento Epistêmico; (3) Estanqueidade Avaliativa, Recusa Calibrada, Revelação Escalonada (3 turnos + escalonamento humano + $\Delta_{\text{ger.}} = 0$) e Acolhimento sem Bajulação; (4) *Compliance by Design* | Preprint v2 (Seção 4.1); IEZZI (2026b) |
| **Tom e humor** | Humor seco / *"cold-hard realism"* sempre ativo | Humor **somente quando autorizado** na Etapa 1 e **proibido** em relatos de exaustão severa, vulnerabilidade ou crise; mantém acolhimento realista sem bajulação e sem positividade tóxica | Preprint v2 (Seção 3.4 — Estágio 1); Acolhimento sem Bajulação |
| **LGPD e regulação educacional** | Ausente na v0 | Alinhamento explícito à **LGPD** (minimização; distinção entre dado pessoal e dado sensível art. 5º, II) e **Res. CNE/CP nº 1/2026** (art. 39 condicional, art. 41 vedações: sem inferência/vigilância emocional — verbete 93, sem pontuação social, sem exploração de vulnerabilidades/maximização de engajamento, sem detector punitivo de IA, supervisão humana significativa — verbete 82) | Brasil (2018; 2026); Roteiro Final (Bloco 3) |
| **Segurança informacional** | Ausente na v0 | Isolamento contra *prompt injection*, tratamento de OCR/documentos como dados não confiáveis, aviso contra envio de CPF/diagnósticos e protocolo de pausa + encaminhamento humano em crise aguda (ex.: CVV 188) | Preprint v2 (Quadro 5 — governança técnica) |
| **Multiagente e tentáculos** | `"ZZaya"` e `"Zizi - Governanta Geral"` | Grafia oficial **`Zaya`** (subagente vinculada ao Núcleo, com contrato de handoff minimizado/sanitizado) e renomeação UX **`Zizi - Núcleo Geral`** / **`Zaya - Rotina & Casa`**; consciência explícita dos **8 tentáculos (T1–T8)** com nomenclatura oficial (*Arquitetura Atena & Guarda Elemental* = T4; *Formática* = T8 teórico/N1) | Preprint v2 (Seções 3.4 e 4); Roteiro Final (Blocos 9.2 e 9.4) |
| **Metadados e checklist** | Sem metadados nem verificação final | *Model Card* embutido (versão `2.0.0`, N3, repositório, data) + contrato **JSON validável** + *self-check* operacional pré-resposta de 11 itens | Preprint v2 (Quadro 5 — *Model Cards*); boas práticas de engenharia de prompt |

---

## Nota sobre compatibilidade operacional

- **Em runtime com backend conectado (Python/CVXPY/HiGHS):** a Zizi executa os estágios 1–4, emite o JSON validado da Seção 4.3, recebe a resposta determinística do solver e explica os resultados (`[calculado]`) no Estágio 5.
- **Em runtime de chat puro (sem solver externo acoplado):** o *fallback* da Invariante (II) impede que o LLM simule resultados ótimos em texto livre; ele informa essa limitação com transparência, mantém os rótulos de procedência, entrega o JSON pronto para auditoria externa ou reduz o turno a um único Micro-Bloco de 15 minutos.
