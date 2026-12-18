"""
Núcleo Zizi — Motor Determinístico Reprodutível (Vetor Colisão + Programação Linear Externa)
===========================================================================================
Implementa integralmente as Equações (1)–(12) do preprint:
    IEZZI, Rodrigo. Ecossistema IEZZI.IA (Núcleo Zizi), 2026.

Camadas implementadas:
  - Camada A (Seção 3.1): Vetor Colisão (Eq. 1), atenuação ótima convexa (Eq. 2),
    política particionada de pesos (Eq. 2a) e duplo portão de segurança global/dimensional (Eq. 2b).
  - Camada B (Seção 3.2): Programação Linear Externa auditável (Eqs. 3–7), incluindo
    vedação formal de alocação pós-prazo (x_{i,t} = 0 para t > D_i na Eq. 7),
    detecção de restrições ativas (A_t e B_t) e barreira epistêmica do Estágio 4.

Backends suportados:
  - "cvxpy"       : CVXPY + solver HiGHS (ambiente de referência do repositório).
  - "scipy_highs" : SciPy linprog(method="highs") (verificação cruzada independente com HiGHS).
  - "auto"        : Usa CVXPY+HiGHS se instalado; caso contrário, utiliza SciPy HiGHS.

Licença: Todos os direitos reservados (© 2026 Rodrigo Iezzi), com exceção para execução
local na verificação e auditoria acadêmica (sem redistribuição ou uso comercial).
"""

from __future__ import annotations

import datetime
import platform
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linprog

try:
    import cvxpy as cp  # type: ignore
    HAS_CVXPY = True
except ImportError:
    cp = None
    HAS_CVXPY = False

try:
    import highspy  # type: ignore
    HIGHS_PY_VERSION = getattr(highspy, "__version__", "installed")
except ImportError:
    HIGHS_PY_VERSION = None


class SchemaValidationError(ValueError):
    """Erro de validação de esquema ou valores fora das escalas admissíveis."""


class EpistemicGateError(ValueError):
    """Bloqueio do Estágio 4: parâmetro [ausente] ou [estimado] sem confirmação humana."""


def detectar_ambiente(backend_usado: str) -> Dict[str, Any]:
    """Registra metadados exatos do ambiente computacional para auditoria."""
    import scipy
    return {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sistema_operacional": f"{platform.system()} {platform.release()}",
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "cvxpy_version": getattr(cp, "__version__", None) if HAS_CVXPY else None,
        "highspy_version": HIGHS_PY_VERSION,
        "solver_efetivo": "HiGHS (via CVXPY)" if backend_usado == "cvxpy" else "HiGHS (via SciPy linprog)",
        "backend": backend_usado,
    }


def _escolher_backend(backend: str = "auto") -> str:
    if backend == "auto":
        return "cvxpy" if HAS_CVXPY else "scipy_highs"
    if backend == "cvxpy" and not HAS_CVXPY:
        raise RuntimeError("Backend 'cvxpy' solicitado, mas CVXPY não está instalado neste ambiente.")
    if backend not in ("cvxpy", "scipy_highs"):
        raise ValueError(f"Backend desconhecido: {backend}")
    return backend


def calibrar_pesos_eq_2a(
    v1: float = 1.0,
    v3: float = 1.0,
    alpha_E: float = 0.50,
    w2: float = 0.25,
    w4: float = 0.25,
    w_min: float = 0.05,
    autor: str = "docente",
    confirmacao_humana: bool = True,
    pesos_anteriores: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """
    Executa a política formal em cinco etapas de calibração de W — Equação (2a).
    Mantém w2 e w4 protegidos sob controle do estudante (w2 + w4 = alpha_E) e
    normaliza (w1, w3) estritamente dentro da parcela curricular complementar (1 - alpha_E).
    """
    if not confirmacao_humana:
        raise EpistemicGateError("Recalibração de pesos bloqueada: confirmação humana explícita obrigatória.")
    if v1 <= 0 or v3 <= 0:
        raise SchemaValidationError("Os pesos curriculares relativos v1 e v3 devem ser estritamente positivos.")
    if not (0.0 < alpha_E < 1.0):
        raise SchemaValidationError("A parcela protegida alpha_E deve pertencer ao intervalo aberto (0, 1).")
    if abs((w2 + w4) - alpha_E) > 1e-9:
        raise SchemaValidationError(f"Violação de consistência: w2 + w4 ({w2 + w4}) != alpha_E ({alpha_E}).")
    if w_min <= 0 or w_min >= 0.25:
        raise SchemaValidationError("O piso positivo w_min deve satisfazer 0 < w_min < 0,25.")

    alpha_D = 1.0 - alpha_E
    w1 = alpha_D * (v1 / (v1 + v3))
    w3 = alpha_D * (v3 / (v1 + v3))
    w = [round(w1, 10), round(w2, 10), round(w3, 10), round(w4, 10)]

    if any(wk < w_min - 1e-12 for wk in w):
        raise SchemaValidationError(
            f"Violação do piso positivo w_min={w_min}: vetor resultante {w} anularia ou comprimiria uma dimensão."
        )
    if abs(sum(w) - 1.0) > 1e-9:
        raise SchemaValidationError(f"Soma dos pesos difere de 1: {sum(w)}")

    return {
        "pesos": w,
        "soma_pesos": float(sum(w)),
        "alpha_E": float(alpha_E),
        "alpha_D": float(alpha_D),
        "v1": float(v1),
        "v3": float(v3),
        "w_min": float(w_min),
        "log_auditoria": {
            "autor": autor,
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "confirmacao_humana": confirmacao_humana,
            "antes": pesos_anteriores if pesos_anteriores is not None else [0.25, 0.25, 0.25, 0.25],
            "depois": w,
        },
    }


def validar_entradas_colisao(
    S: List[float],
    E: List[float],
    W: List[float],
    gamma: List[float],
    B_max: float,
    u_t: List[float],
    tau: float,
    theta: List[float],
    rotulos_S: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Valida escalas [0, 1]^4, positividade e barreira epistêmica da Etapa A."""
    for nome, vec in [("S", S), ("E", E), ("W", W), ("gamma", gamma), ("u_t", u_t), ("theta", theta)]:
        if len(vec) != 4:
            raise SchemaValidationError(f"Vetor '{nome}' deve ter dimensão 4; recebido {len(vec)}.")

    if any(v is None or not (0.0 <= float(v) <= 1.0) for v in S):
        raise SchemaValidationError("Todas as coordenadas de S devem pertencer a [0, 1].")
    if any(v is None or not (0.0 <= float(v) <= 1.0) for v in E):
        raise SchemaValidationError("Todas as coordenadas de E devem pertencer a [0, 1].")
    if any(float(v) <= 0.0 for v in W) or abs(sum(W) - 1.0) > 1e-9:
        raise SchemaValidationError("Pesos W devem ser estritamente positivos e somar 1.")
    if any(float(v) <= 0.0 for v in gamma):
        raise SchemaValidationError("Custos instrucionais gamma_k devem ser estritamente positivos.")
    if float(B_max) <= 0.0:
        raise SchemaValidationError("Orçamento de carga extrínseca B_max deve ser positivo.")
    if any(not (0.0 <= float(v) <= 1.0) for v in u_t):
        raise SchemaValidationError("Tetos de desvanecimento u_k(t) devem pertencer a [0, 1].")
    if not (0.0 <= float(tau) <= 1.0) or any(not (0.0 <= float(v) <= 1.0) for v in theta):
        raise SchemaValidationError("Limiares tau e theta_k devem pertencer a [0, 1].")

    if rotulos_S is not None:
        for idx, meta in enumerate(rotulos_S):
            rotulo = meta.get("rotulo")
            if rotulo == "[ausente]":
                raise EpistemicGateError(f"Coordenada S[{idx}] marcada como [ausente]: coleta obrigatória antes do cálculo.")
            if rotulo == "[estimado]" and not meta.get("confirmado", False):
                raise EpistemicGateError(f"Coordenada S[{idx}] marcada como [estimado] sem confirmação humana.")


def resolver_vetor_colisao(
    S: List[float],
    E: List[float],
    W: List[float],
    gamma: List[float],
    B_max: float,
    u_t: List[float],
    tau: float = 0.20,
    theta: Optional[List[float]] = None,
    rotulos_S: Optional[List[Dict[str, Any]]] = None,
    exaustao_aguda_declarada: bool = False,
    backend: str = "auto",
) -> Dict[str, Any]:
    """
    Resolve o Vetor Colisão (Eq. 1), a atenuação ótima admissível (Eq. 2) e o
    duplo portão de segurança global e dimensional (Eq. 2b).
    """
    if theta is None:
        theta = [0.50, 0.50, 0.50, 0.50]

    validar_entradas_colisao(S, E, W, gamma, B_max, u_t, tau, theta, rotulos_S)
    be = _escolher_backend(backend)

    S_arr = np.array(S, dtype=float)
    E_arr = np.array(E, dtype=float)
    W_arr = np.array(W, dtype=float)
    g_arr = np.array(gamma, dtype=float)
    u_arr = np.array(u_t, dtype=float)
    th_arr = np.array(theta, dtype=float)

    C = E_arr - S_arr
    c_pos = np.maximum(0.0, C)
    J_inicial = float(np.dot(W_arr, c_pos))

    # Teto efetivo por dimensão impede andaime redundante onde c_k <= 0 (efeito de reversão da expertise)
    u_efetivo = np.minimum(u_arr, c_pos)

    if be == "cvxpy":
        delta = cp.Variable(4, nonneg=True)
        z = cp.Variable(4, nonneg=True)
        restricoes = [
            z >= C - delta,
            delta <= u_efetivo,
            g_arr @ delta <= B_max,
        ]
        prob = cp.Problem(cp.Minimize(W_arr @ z), restricoes)
        prob.solve(solver=cp.HIGHS)
        status = str(prob.status)
        delta_opt = np.array(delta.value, dtype=float)
        rho_opt = np.maximum(0.0, C - delta_opt)
        J_opt = float(np.dot(W_arr, rho_opt))
    else:
        # Variáveis: [delta_0..3, z_0..3]
        c_obj = np.concatenate([np.zeros(4), W_arr])
        # Restrições <= :
        # 1) -delta_k - z_k <= -C_k   (equivalente a z_k >= C_k - delta_k)
        # 2) sum(gamma_k * delta_k) <= B_max
        A_ub = np.zeros((5, 8))
        b_ub = np.zeros(5)
        for k in range(4):
            A_ub[k, k] = -1.0
            A_ub[k, 4 + k] = -1.0
            b_ub[k] = -C[k]
        A_ub[4, :4] = g_arr
        b_ub[4] = B_max
        bounds = [(0.0, float(u_efetivo[k])) for k in range(4)] + [(0.0, None) for _ in range(4)]
        res = linprog(c_obj, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
        status = "optimal" if res.success else res.message
        if not res.success:
            raise RuntimeError(f"Falha no solver HiGHS (Etapa A): {res.message}")
        delta_opt = res.x[:4]
        rho_opt = np.maximum(0.0, C - delta_opt)
        J_opt = float(np.dot(W_arr, rho_opt))

    tol = 1e-7
    portao_global_ok = (J_opt <= tau + tol)
    violacoes_dim = [k + 1 for k in range(4) if rho_opt[k] > th_arr[k] + tol]
    portao_dimensional_ok = (len(violacoes_dim) == 0)
    alertas_fronteira = [k + 1 for k in range(4) if abs(rho_opt[k] - th_arr[k]) <= 1e-6 and portao_dimensional_ok]

    if exaustao_aguda_declarada:
        decisao = "BLOQUEIO_EXAUSTAO_DECLARADA"
        protocolo = "PROTOCOLO_MICRO_BLOCO_15_MIN"
    elif not portao_global_ok and not portao_dimensional_ok:
        decisao = "DUPLO_BLOQUEIO"
        protocolo = "PROTOCOLO_MICRO_BLOCO_15_MIN"
    elif not portao_dimensional_ok:
        decisao = "BLOQUEIO_DIMENSIONAL"
        protocolo = "PROTOCOLO_MICRO_BLOCO_15_MIN"
    elif not portao_global_ok:
        decisao = "BLOQUEIO_GLOBAL"
        protocolo = "PROTOCOLO_MICRO_BLOCO_15_MIN"
    elif alertas_fronteira:
        decisao = "APROVADO_COM_ALERTA_MATERIAL"
        protocolo = "LIBERAR_ETAPA_B_COM_ALERTA"
    else:
        decisao = "APROVADO_ETAPA_B"
        protocolo = "LIBERAR_ETAPA_B"

    custo_usado = float(np.dot(g_arr, delta_opt))
    restricoes_ativas = []
    if abs(custo_usado - B_max) <= 1e-6:
        restricoes_ativas.append("B_max")
    for k in range(4):
        if u_arr[k] > 0 and abs(delta_opt[k] - u_arr[k]) <= 1e-6:
            restricoes_ativas.append(f"u_{k+1}")

    return {
        "status_solver": status,
        "backend": be,
        "C": [round(float(v), 6) for v in C],
        "J_inicial": round(J_inicial, 6),
        "Delta_otimo": [round(float(v), 6) for v in delta_opt],
        "residuos_rho": [round(float(v), 6) for v in rho_opt],
        "J_residual": round(J_opt, 6),
        "custo_instrucional_usado": round(custo_usado, 6),
        "B_max": float(B_max),
        "restricoes_ativas": restricoes_ativas,
        "duplo_portao": {
            "tau": float(tau),
            "theta": [float(v) for v in th_arr],
            "portao_global_ok": bool(portao_global_ok),
            "portao_dimensional_ok": bool(portao_dimensional_ok),
            "dimensoes_violadas": violacoes_dim,
            "dimensoes_na_fronteira": alertas_fronteira,
            "decisao": decisao,
            "protocolo": protocolo,
            "passa_para_etapa_B": bool(portao_global_ok and portao_dimensional_ok and not exaustao_aguda_declarada),
        },
    }


def validar_entradas_pl(
    atividades: List[Dict[str, Any]],
    A: List[float],
    B: List[float],
    U: Optional[List[Tuple[int, int]]] = None,
) -> None:
    """Valida esquema, domínios físicos e barreira epistêmica (Estágio 4) da Etapa B."""
    T = len(A)
    if T == 0 or len(B) != T:
        raise SchemaValidationError("Os vetores A (tempo líquido) e B (esforço) devem ser não vazios e ter o mesmo comprimento T.")
    if any(float(a) < 0.0 for a in A):
        raise SchemaValidationError("Disponibilidade de tempo A_t não pode ser negativa.")
    if any(float(b) < 0.0 for b in B):
        raise SchemaValidationError("Orçamento de esforço B_t não pode ser negativo.")
    if not atividades:
        raise SchemaValidationError("É necessário informar ao menos uma atividade.")

    N = len(atividades)
    for idx, act in enumerate(atividades, start=1):
        # Checagem epistêmica (Estágio 4)
        for campo in ("h", "D", "p", "q"):
            if campo not in act or act[campo] is None:
                raise EpistemicGateError(f"Atividade {idx}: parâmetro '{campo}' ausente ([ausente]).")
        rotulos = act.get("rotulos", {})
        for campo, meta in rotulos.items():
            rot = meta.get("rotulo")
            if rot == "[ausente]":
                raise EpistemicGateError(f"Atividade {idx}: campo '{campo}' marcado como [ausente].")
            if rot == "[estimado]" and not meta.get("confirmado", False):
                raise EpistemicGateError(
                    f"Atividade {idx}: campo '{campo}' marcado como [estimado] sem confirmação humana obrigatória."
                )

        if float(act["h"]) <= 0.0:
            raise SchemaValidationError(f"Atividade {idx}: demanda horária h_i deve ser positiva.")
        if not isinstance(act["D"], int) or not (0 <= act["D"] <= T):
            raise SchemaValidationError(f"Atividade {idx}: prazo D_i deve ser inteiro em [0, {T}]. (D_i=0 modela prazo já vencido).")
        if float(act["p"]) <= 0.0:
            raise SchemaValidationError(f"Atividade {idx}: prioridade p_i deve ser estritamente positiva.")
        if float(act["q"]) <= 0.0:
            raise SchemaValidationError(f"Atividade {idx}: esforço q_i deve ser estritamente positivo.")

    if U:
        for (i, t) in U:
            if not (1 <= i <= N and 1 <= t <= T):
                raise SchemaValidationError(f"Par indisponível ({i}, {t}) fora dos limites (1..{N}, 1..{T}).")


def resolver_programacao_linear(
    atividades: List[Dict[str, Any]],
    A: List[float],
    B: List[float],
    U: Optional[List[Tuple[int, int]]] = None,
    backend: str = "auto",
) -> Dict[str, Any]:
    """
    Resolve as Equações (3)–(7) de Programação Linear Externa:
      Minimizar Z = sum_i p_i * s_i                                     (3)
      s.a.  sum_{t=1}^{D_i} x_{i,t} + s_i = h_i,   forall i             (4)
            sum_{i=1}^{N}   x_{i,t}      <= A_t,   forall t             (5)
            sum_{i=1}^{N} q_i * x_{i,t}  <= B_t,   forall t             (6)
            x_{i,t} = 0  forall (i,t) in U;
            x_{i,t} = 0  forall t > D_i;                                (7)
            x_{i,t} >= 0, s_i >= 0
    """
    validar_entradas_pl(atividades, A, B, U)
    be = _escolher_backend(backend)

    N = len(atividades)
    T = len(A)
    U_set = set(tuple(pair) for pair in (U or []))

    h = np.array([float(a["h"]) for a in atividades])
    D = [int(a["D"]) for a in atividades]
    p = np.array([float(a["p"]) for a in atividades])
    q = np.array([float(a["q"]) for a in atividades])
    A_arr = np.array(A, dtype=float)
    B_arr = np.array(B, dtype=float)

    if be == "cvxpy":
        x = cp.Variable((N, T), nonneg=True)
        s = cp.Variable(N, nonneg=True)
        restricoes = []
        # Eq. (4): cobertura até o prazo D_i
        for i in range(N):
            if D[i] >= 1:
                restricoes.append(cp.sum(x[i, :D[i]]) + s[i] == h[i])
            else:
                restricoes.append(s[i] == h[i])
        # Eqs. (5) e (6): tempo líquido e esforço por período
        for t in range(T):
            restricoes.append(cp.sum(x[:, t]) <= A_arr[t])
            restricoes.append(q @ x[:, t] <= B_arr[t])
        # Eq. (7): indisponibilidade U e vedação explícita pós-prazo (t > D_i)
        for i in range(N):
            for t in range(T):
                if (i + 1, t + 1) in U_set or (t + 1) > D[i]:
                    restricoes.append(x[i, t] == 0)

        prob = cp.Problem(cp.Minimize(p @ s), restricoes)
        prob.solve(solver=cp.HIGHS)
        status = str(prob.status)
        X_opt = np.array(x.value, dtype=float)
        s_opt = np.array(s.value, dtype=float)
        Z_opt = float(prob.value)
    else:
        # Vetor de variáveis: [x_{0,0}..x_{N-1,T-1}, s_0..s_{N-1}]
        num_x = N * T
        num_vars = num_x + N
        c_obj = np.zeros(num_vars)
        c_obj[num_x:] = p

        # Igualdades — Eq. (4)
        A_eq = np.zeros((N, num_vars))
        b_eq = h.copy()
        for i in range(N):
            for t in range(min(D[i], T)):
                A_eq[i, i * T + t] = 1.0
            A_eq[i, num_x + i] = 1.0

        # Desigualdades — Eqs. (5) e (6)
        A_ub = np.zeros((2 * T, num_vars))
        b_ub = np.zeros(2 * T)
        for t in range(T):
            for i in range(N):
                A_ub[t, i * T + t] = 1.0
                A_ub[T + t, i * T + t] = q[i]
            b_ub[t] = A_arr[t]
            b_ub[T + t] = B_arr[t]

        # Limites — Eq. (7): x_{i,t} = 0 para (i,t) in U e para t > D_i
        bounds = []
        for i in range(N):
            for t in range(T):
                if (i + 1, t + 1) in U_set or (t + 1) > D[i]:
                    bounds.append((0.0, 0.0))
                else:
                    bounds.append((0.0, None))
        for _ in range(N):
            bounds.append((0.0, None))

        res = linprog(c_obj, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
        status = "optimal" if res.success else res.message
        if not res.success:
            raise RuntimeError(f"Falha no solver HiGHS (Etapa B): {res.message}")
        X_opt = res.x[:num_x].reshape((N, T))
        s_opt = res.x[num_x:]
        Z_opt = float(res.fun)

    # Limpeza numérica de zeros residuais (< 1e-9)
    X_opt = np.where(np.abs(X_opt) < 1e-9, 0.0, X_opt)
    s_opt = np.where(np.abs(s_opt) < 1e-9, 0.0, s_opt)

    # Verificação explícita da nova cláusula da Eq. (7): x_{i,t} == 0 para t > D_i
    violacao_pos_prazo = []
    for i in range(N):
        for t in range(T):
            if (t + 1) > D[i] and X_opt[i, t] > 1e-9:
                violacao_pos_prazo.append((i + 1, t + 1, float(X_opt[i, t])))

    tempo_usado = [float(np.sum(X_opt[:, t])) for t in range(T)]
    esforco_usado = [float(np.dot(q, X_opt[:, t])) for t in range(T)]

    restricoes_ativas_tempo = [f"A_{t+1}" for t in range(T) if abs(tempo_usado[t] - A_arr[t]) <= 1e-6]
    restricoes_ativas_esforco = [f"B_{t+1}" for t in range(T) if abs(esforco_usado[t] - B_arr[t]) <= 1e-6]

    # Diagnóstico auditável por atividade
    diagnosticos = []
    for i in range(N):
        if s_opt[i] <= 1e-6:
            diag = "Cobertura integral até o prazo."
        elif D[i] == 0:
            diag = "Prazo vencido (D_i = 0): alocação vedada pela Eq. (7); demanda integral em déficit."
        else:
            dias_elegiveis = [t for t in range(D[i]) if (i + 1, t + 1) not in U_set]
            ativos_A = [f"A_{t+1}" for t in dias_elegiveis if f"A_{t+1}" in restricoes_ativas_tempo]
            ativos_B = [f"B_{t+1}" for t in dias_elegiveis if f"B_{t+1}" in restricoes_ativas_esforco]
            causas = []
            if ativos_B:
                causas.append(f"orçamento de esforço ({', '.join(ativos_B)})")
            if ativos_A:
                causas.append(f"tempo líquido ({', '.join(ativos_A)})")
            diag = "Limitado por " + " e ".join(causas) + "." if causas else "Limitado por indisponibilidade/prioridade."
        diagnosticos.append({
            "atividade_id": i + 1,
            "nome": atividades[i].get("nome", f"Atividade {i+1}"),
            "alocacoes_por_periodo": [round(float(v), 6) for v in X_opt[i, :]],
            "deficit_s_i": round(float(s_opt[i]), 6),
            "diagnostico_auditavel": diag,
        })

    return {
        "status_solver": status,
        "backend": be,
        "Z_otimo": round(Z_opt, 6),
        "alocacoes_X": [[round(float(v), 6) for v in row] for row in X_opt],
        "deficits_s": [round(float(v), 6) for v in s_opt],
        "tempo_usado_por_periodo": [round(v, 6) for v in tempo_usado],
        "tempo_disponivel_A": [float(v) for v in A_arr],
        "esforco_usado_por_periodo": [round(v, 6) for v in esforco_usado],
        "esforco_disponivel_B": [float(v) for v in B_arr],
        "restricoes_ativas": {
            "tempo_A": restricoes_ativas_tempo,
            "esforco_B": restricoes_ativas_esforco,
        },
        "violacoes_pos_prazo_eq7": violacao_pos_prazo,
        "diagnosticos_por_atividade": diagnosticos,
    }


def executar_auditoria_completa(caminho_cenarios: str = "cenarios_secao_3_3.json", backend: str = "auto") -> Dict[str, Any]:
    """Carrega os cenários da Seção 3.3, executa todas as camadas e retorna o relatório JSON."""
    import json
    with open(caminho_cenarios, "r", encoding="utf-8") as f:
        dados = json.load(f)

    be = _escolher_backend(backend)
    cfg = dados["parametros_comuns_etapa_A"]

    calib_base = calibrar_pesos_eq_2a(
        v1=cfg["v1"], v3=cfg["v3"], alpha_E=cfg["alpha_E"],
        w2=cfg["w2"], w4=cfg["w4"], w_min=cfg["w_min"],
        autor="configuracao_inicial_simetrica", confirmacao_humana=True,
    )
    W = calib_base["pesos"]

    res_base_A = resolver_vetor_colisao(
        S=dados["etapa_A_cenario_base"]["S"], E=cfg["E"], W=W,
        gamma=cfg["gamma"], B_max=cfg["B_max"], u_t=cfg["u_t"],
        tau=cfg["tau"], theta=cfg["theta"], backend=be,
    )
    res_estresse_1 = resolver_vetor_colisao(
        S=dados["etapa_A_estresse_1_dimensional"]["S"], E=cfg["E"], W=W,
        gamma=cfg["gamma"], B_max=cfg["B_max"], u_t=cfg["u_t"],
        tau=cfg["tau"], theta=cfg["theta"], backend=be,
    )
    res_estresse_2 = resolver_vetor_colisao(
        S=dados["etapa_A_estresse_2_duplo_bloqueio"]["S"], E=cfg["E"], W=W,
        gamma=cfg["gamma"], B_max=cfg["B_max"], u_t=cfg["u_t"],
        tau=cfg["tau"], theta=cfg["theta"], backend=be,
    )

    etapa_B = dados["etapa_B_programacao_linear"]
    res_etapa_B = resolver_programacao_linear(
        atividades=etapa_B["atividades"],
        A=etapa_B["A"],
        B=etapa_B["B"],
        U=[tuple(par) for par in etapa_B["U"]],
        backend=be,
    )

    return {
        "projeto": "Ecossistema IEZZI.IA — Núcleo Zizi (Bloco 5: Reprodutibilidade Computacional)",
        "ambiente": detectar_ambiente(be),
        "calibracao_pesos_eq_2a": calib_base,
        "etapa_A_cenario_base": res_base_A,
        "etapa_A_estresse_1_dimensional": res_estresse_1,
        "etapa_A_estresse_2_duplo_bloqueio": res_estresse_2,
        "etapa_B_programacao_linear": res_etapa_B,
    }


if __name__ == "__main__":
    import json
    relatorio = executar_auditoria_completa("cenarios_secao_3_3.json", backend="auto")
    with open("auditoria_secao_3_3.json", "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)
    print("Auditoria concluída com sucesso. Arquivo salvo em auditoria_secao_3_3.json.")
    print(f"  Etapa A Base      : J0={relatorio['etapa_A_cenario_base']['J_inicial']}, J*={relatorio['etapa_A_cenario_base']['J_residual']}, rho4={relatorio['etapa_A_cenario_base']['residuos_rho'][3]}, decisao={relatorio['etapa_A_cenario_base']['duplo_portao']['decisao']}")
    print(f"  Estresse 1 (Dim.) : J*={relatorio['etapa_A_estresse_1_dimensional']['J_residual']}, rho4={relatorio['etapa_A_estresse_1_dimensional']['residuos_rho'][3]}, decisao={relatorio['etapa_A_estresse_1_dimensional']['duplo_portao']['decisao']}")
    print(f"  Estresse 2 (Duplo): J*={relatorio['etapa_A_estresse_2_duplo_bloqueio']['J_residual']}, rho4={relatorio['etapa_A_estresse_2_duplo_bloqueio']['residuos_rho'][3]}, decisao={relatorio['etapa_A_estresse_2_duplo_bloqueio']['duplo_portao']['decisao']}")
    print(f"  Etapa B (PL)      : Z*={relatorio['etapa_B_programacao_linear']['Z_otimo']}, deficits={relatorio['etapa_B_programacao_linear']['deficits_s']}, ativas={relatorio['etapa_B_programacao_linear']['restricoes_ativas']}")
