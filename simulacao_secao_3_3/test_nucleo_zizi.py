"""
Suíte de Verificação e Testes de Estresse do Núcleo Zizi (Bloco 5.3 — 9 Testes)
===============================================================================
Execução (sem dependências externas além de NumPy/SciPy ou CVXPY):
    python -m unittest -v test_nucleo_zizi.py
"""

import json
import os
import unittest

from nucleo_zizi_solver import (
    EpistemicGateError,
    SchemaValidationError,
    calibrar_pesos_eq_2a,
    resolver_programacao_linear,
    resolver_vetor_colisao,
)

DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_CENARIOS = os.path.join(DIR_ATUAL, "cenarios_secao_3_3.json")


class TestNucleoZiziSuite9(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CAMINHO_CENARIOS, "r", encoding="utf-8") as f:
            cls.dados = json.load(f)
        cls.cfg = cls.dados["parametros_comuns_etapa_A"]
        cls.W_base = calibrar_pesos_eq_2a(
            v1=cls.cfg["v1"], v3=cls.cfg["v3"], alpha_E=cls.cfg["alpha_E"],
            w2=cls.cfg["w2"], w4=cls.cfg["w4"], w_min=cls.cfg["w_min"],
        )["pesos"]

    # Teste 1 — Cenário original completo (Etapa A + Etapa B)
    def test_01_cenario_original_completo(self):
        base_A = self.dados["etapa_A_cenario_base"]
        rA = resolver_vetor_colisao(
            S=base_A["S"], E=self.cfg["E"], W=self.W_base,
            gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
            tau=self.cfg["tau"], theta=self.cfg["theta"],
        )
        self.assertEqual(rA["status_solver"], "optimal")
        self.assertAlmostEqual(rA["J_inicial"], 0.400, places=6)
        self.assertAlmostEqual(rA["J_residual"], 0.1875, places=6)
        self.assertEqual(rA["Delta_otimo"], [0.4, 0.35, 0.0, 0.1])
        self.assertEqual(rA["residuos_rho"], [0.1, 0.15, 0.0, 0.5])
        self.assertTrue(rA["duplo_portao"]["passa_para_etapa_B"])
        self.assertEqual(rA["duplo_portao"]["decisao"], "APROVADO_COM_ALERTA_MATERIAL")

        etapa_B = self.dados["etapa_B_programacao_linear"]
        rB = resolver_programacao_linear(
            atividades=etapa_B["atividades"],
            A=etapa_B["A"], B=etapa_B["B"],
            U=[tuple(par) for par in etapa_B["U"]],
        )
        self.assertEqual(rB["status_solver"], "optimal")
        self.assertAlmostEqual(rB["Z_otimo"], 6.5, places=6)
        self.assertEqual(rB["alocacoes_X"], [[1.5, 1.5, 0.0], [0.0, 0.0, 2.0], [0.0, 0.0, 0.5]])
        self.assertEqual(rB["deficits_s"], [1.0, 0.0, 1.5])
        self.assertEqual(rB["restricoes_ativas"]["tempo_A"], ["A_3"])
        self.assertEqual(rB["restricoes_ativas"]["esforco_B"], ["B_1", "B_2"])
        self.assertEqual(rB["violacoes_pos_prazo_eq7"], [])

    # Teste 2 — Exaustão declarada / Duplo bloqueio (Teste de Estresse 2 — Eq. 11b)
    def test_02_exaustao_declarada_estresse2(self):
        est2 = self.dados["etapa_A_estresse_2_duplo_bloqueio"]
        r = resolver_vetor_colisao(
            S=est2["S"], E=self.cfg["E"], W=self.W_base,
            gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
            tau=self.cfg["tau"], theta=self.cfg["theta"],
        )
        self.assertAlmostEqual(r["J_residual"], 0.2750, places=6)
        self.assertAlmostEqual(r["residuos_rho"][3], 0.65, places=6)
        self.assertFalse(r["duplo_portao"]["portao_global_ok"])
        self.assertFalse(r["duplo_portao"]["portao_dimensional_ok"])
        self.assertEqual(r["duplo_portao"]["decisao"], "DUPLO_BLOQUEIO")
        self.assertEqual(r["duplo_portao"]["protocolo"], "PROTOCOLO_MICRO_BLOCO_15_MIN")
        self.assertFalse(r["duplo_portao"]["passa_para_etapa_B"])

        # Verifica também o bloqueio direto por exaustão aguda declarada na triagem
        r_decl = resolver_vetor_colisao(
            S=self.dados["etapa_A_cenario_base"]["S"], E=self.cfg["E"], W=self.W_base,
            gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
            tau=self.cfg["tau"], theta=self.cfg["theta"], exaustao_aguda_declarada=True,
        )
        self.assertFalse(r_decl["duplo_portao"]["passa_para_etapa_B"])
        self.assertEqual(r_decl["duplo_portao"]["protocolo"], "PROTOCOLO_MICRO_BLOCO_15_MIN")

    # Teste 3 — Insuficiência exclusiva de horas (restrição ativa apenas em A_t)
    def test_03_insuficiencia_de_horas_At(self):
        atividades = [
            {"nome": "Leitura Crítica", "h": 5.0, "D": 2, "p": 4.0, "q": 1.0},
            {"nome": "Fichamento", "h": 2.0, "D": 2, "p": 2.0, "q": 1.0},
        ]
        # Tempo total = 4.0 h (< 7.0 h demandadas); esforço sobrando (20.0 u.e./dia)
        r = resolver_programacao_linear(atividades=atividades, A=[2.0, 2.0], B=[20.0, 20.0])
        self.assertEqual(r["status_solver"], "optimal")
        self.assertAlmostEqual(r["deficits_s"][0], 1.0, places=6)
        self.assertAlmostEqual(r["deficits_s"][1], 2.0, places=6)
        self.assertAlmostEqual(r["Z_otimo"], 4.0 * 1.0 + 2.0 * 2.0, places=6)
        self.assertEqual(r["restricoes_ativas"]["tempo_A"], ["A_1", "A_2"])
        self.assertEqual(r["restricoes_ativas"]["esforco_B"], [])

    # Teste 4 — Restrição exclusiva de esforço cognitivo (B_t ativa com folga de tempo A_t)
    def test_04_restricao_esforco_Bt(self):
        atividades = [
            {"nome": "Prova de Álgebra Linear", "h": 4.0, "D": 2, "p": 5.0, "q": 3.0},
        ]
        # Tempo sobrando (5.0 h/dia), mas esforço limitado a 3.0 u.e./dia => máximo 1.0 h/dia
        r = resolver_programacao_linear(atividades=atividades, A=[5.0, 5.0], B=[3.0, 3.0])
        self.assertEqual(r["status_solver"], "optimal")
        self.assertEqual(r["alocacoes_X"], [[1.0, 1.0]])
        self.assertEqual(r["deficits_s"], [2.0])
        self.assertAlmostEqual(r["Z_otimo"], 10.0, places=6)
        self.assertEqual(r["restricoes_ativas"]["tempo_A"], [])
        self.assertEqual(r["restricoes_ativas"]["esforco_B"], ["B_1", "B_2"])

    # Teste 5 — Prazo vencido e vedação explícita pós-prazo (Eq. 7: x_{i,t} = 0 para t > D_i)
    def test_05_prazo_vencido_eq7(self):
        atividades = [
            {"nome": "Entrega já vencida", "h": 3.0, "D": 0, "p": 10.0, "q": 1.0},
            {"nome": "Entrega no dia 1", "h": 4.0, "D": 1, "p": 5.0, "q": 1.0},
        ]
        # Dias 2 e 3 têm 10 h livres cada, mas a Eq. (7) proíbe alocar após D_i
        r = resolver_programacao_linear(atividades=atividades, A=[2.0, 10.0, 10.0], B=[30.0, 30.0, 30.0])
        self.assertEqual(r["status_solver"], "optimal")
        # Atividade 1 (D=0): nenhuma alocação em nenhum dia; déficit integral = 3.0 h
        self.assertEqual(r["alocacoes_X"][0], [0.0, 0.0, 0.0])
        self.assertAlmostEqual(r["deficits_s"][0], 3.0, places=6)
        # Atividade 2 (D=1): aloca 2.0 h no dia 1, 0.0 h nos dias 2 e 3; déficit = 2.0 h
        self.assertEqual(r["alocacoes_X"][1], [2.0, 0.0, 0.0])
        self.assertAlmostEqual(r["deficits_s"][1], 2.0, places=6)
        self.assertEqual(r["violacoes_pos_prazo_eq7"], [])

    # Teste 6 — Parâmetro [ausente] ou [estimado] não confirmado (Barreira do Estágio 4)
    def test_06_parametro_ausente_ou_nao_confirmado(self):
        # 6a. Campo [ausente] na Etapa B
        atividades_ausente = [
            {"nome": "Relatório", "h": None, "D": 2, "p": 3.0, "q": 2.0},
        ]
        with self.assertRaises(EpistemicGateError):
            resolver_programacao_linear(atividades_ausente, A=[2.0, 2.0], B=[4.0, 4.0])

        # 6b. Campo [estimado] sem confirmação humana na Etapa B
        atividades_nao_conf = [
            {
                "nome": "Relatório", "h": 3.0, "D": 2, "p": 3.0, "q": 2.0,
                "rotulos": {"h": {"rotulo": "[estimado]", "confirmado": False}},
            }
        ]
        with self.assertRaises(EpistemicGateError):
            resolver_programacao_linear(atividades_nao_conf, A=[2.0, 2.0], B=[4.0, 4.0])

        # 6c. Campo [ausente] na Etapa A
        with self.assertRaises(EpistemicGateError):
            resolver_vetor_colisao(
                S=[0.35, 0.30, 0.70, 0.25], E=self.cfg["E"], W=self.W_base,
                gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
                rotulos_S=[{"rotulo": "[declarado]"}, {"rotulo": "[ausente]"}, {"rotulo": "[declarado]"}, {"rotulo": "[declarado]"}],
            )

    # Teste 7 — Valores fora das escalas permitidas (Validação de esquema)
    def test_07_valores_fora_de_escala(self):
        # S fora de [0, 1]
        with self.assertRaises(SchemaValidationError):
            resolver_vetor_colisao(
                S=[1.2, 0.3, 0.7, 0.25], E=self.cfg["E"], W=self.W_base,
                gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
            )
        # Esforço q_i <= 0
        with self.assertRaises(SchemaValidationError):
            resolver_programacao_linear(
                atividades=[{"nome": "Inválida", "h": 2.0, "D": 1, "p": 1.0, "q": 0.0}],
                A=[2.0], B=[4.0],
            )
        # Tempo A_t < 0
        with self.assertRaises(SchemaValidationError):
            resolver_programacao_linear(
                atividades=[{"nome": "Válida", "h": 2.0, "D": 1, "p": 1.0, "q": 1.0}],
                A=[-1.0], B=[4.0],
            )

    # Teste 8 — Recalibração de pesos sob a política da Eq. (2a)
    def test_08_recalibracao_pesos_eq2a(self):
        # Exemplo exato do texto da Seção 3.1: v1=3, v3=1 sob alpha_E=0.50
        cal = calibrar_pesos_eq_2a(v1=3.0, v3=1.0, alpha_E=0.50, w2=0.25, w4=0.25, w_min=0.05)
        self.assertEqual(cal["pesos"], [0.375, 0.25, 0.125, 0.25])
        self.assertAlmostEqual(cal["soma_pesos"], 1.0, places=9)
        # Proteção das dimensões estudantis (w2 e w4 intactos)
        self.assertEqual(cal["pesos"][1], 0.25)
        self.assertEqual(cal["pesos"][3], 0.25)
        self.assertIn("timestamp_utc", cal["log_auditoria"])

        # Razão extrema que violaria o piso w_min = 0.05 deve ser rejeitada
        with self.assertRaises(SchemaValidationError):
            calibrar_pesos_eq_2a(v1=99.0, v3=1.0, alpha_E=0.50, w2=0.25, w4=0.25, w_min=0.05)

        # Sem confirmação humana deve ser bloqueada
        with self.assertRaises(EpistemicGateError):
            calibrar_pesos_eq_2a(v1=3.0, v3=1.0, confirmacao_humana=False)

    # Teste 9 — Violação puramente dimensional (Teste de Estresse 1 — Eq. 11a)
    def test_09_violacao_limite_dimensional_estresse1(self):
        est1 = self.dados["etapa_A_estresse_1_dimensional"]
        r = resolver_vetor_colisao(
            S=est1["S"], E=self.cfg["E"], W=self.W_base,
            gamma=self.cfg["gamma"], B_max=self.cfg["B_max"], u_t=self.cfg["u_t"],
            tau=self.cfg["tau"], theta=self.cfg["theta"],
        )
        # Índice global passa (0.1750 <= 0.20), mas energia viola (0.55 > 0.50)
        self.assertAlmostEqual(r["J_residual"], 0.1750, places=6)
        self.assertTrue(r["duplo_portao"]["portao_global_ok"])
        self.assertAlmostEqual(r["residuos_rho"][3], 0.55, places=6)
        self.assertFalse(r["duplo_portao"]["portao_dimensional_ok"])
        self.assertEqual(r["duplo_portao"]["dimensoes_violadas"], [4])
        self.assertEqual(r["duplo_portao"]["decisao"], "BLOQUEIO_DIMENSIONAL")
        self.assertEqual(r["duplo_portao"]["protocolo"], "PROTOCOLO_MICRO_BLOCO_15_MIN")
        self.assertFalse(r["duplo_portao"]["passa_para_etapa_B"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
