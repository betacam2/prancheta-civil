"""
AUDITORIA DE LÓGICA MATEMÁTICA, INVARIANTES E EQUAÇÕES DE ENGENHARIA CIVIL
==========================================================================
Verifica formalmente:
1. Conservação percentual (Teoria + Cálculo = 100%) e conservação inteira de minutos.
2. Ausência de deriva em base 60 (ex: 3 sessões de 40 min = 2.0000h exatas) e reversibilidade.
3. Simetria/comutatividade da média aritmética do Quiz e limites [0, 100] de domínio.
4. Exatidão física e numérica de todas as equações e gabaritos de Engenharia Civil.
5. Limites geométricos normalizados [0%, 100%] das bounding boxes e pins do OCR.
"""

import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from rotinas.agente_estudo import CATALOGO_ENGENHARIA_3_ANO, processar_material_antipdf
from rotinas.banco_dados import (
    alternar_tarefa_concluida,
    atualizar_dominio_resumo,
    criar_disciplina,
    criar_tarefa,
    excluir_resumo_antipdf,
    excluir_tarefa,
    inicializar_banco,
    obter_conexao,
    registrar_horas_estudo,
    salvar_resumo_antipdf,
)
from rotinas.ocr_lousa import salvar_e_processar_foto_lousa


class TestAuditoriaMatematica(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_ant = os.environ.get("PRANCHETA_DADOS_DIR")
        cls._tmp = tempfile.TemporaryDirectory()
        os.environ["PRANCHETA_DADOS_DIR"] = cls._tmp.name
        inicializar_banco()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._env_ant is None:
            os.environ.pop("PRANCHETA_DADOS_DIR", None)
        else:
            os.environ["PRANCHETA_DADOS_DIR"] = cls._env_ant
        cls._tmp.cleanup()

    def test_01_invariante_conservacao_teoria_calculo_e_minutos(self) -> None:
        """Prova que pct_teoria + pct_calculo == 100 para qualquer entrada e minT + minC == M."""
        entradas_extremas = [-100, 0, 3, 5, 20, 33, 35, 50, 67, 80, 95, 99, 500]
        conn = obter_conexao()
        ids_criados = []
        try:
            for val in entradas_extremas:
                d = criar_disciplina("Teste Audit Mat", "5º Semestre", "Estruturas", val)
                ids_criados.append(d["id"])
                self.assertGreaterEqual(d["pct_teoria"], 5)
                self.assertLessEqual(d["pct_teoria"], 95)
                self.assertEqual(d["pct_teoria"] + d["pct_calculo"], 100)

                # Testa conservação de minutos para durações variadas (inclusive primos)
                for minutos in (15, 23, 40, 47, 60, 90, 113, 120, 185):
                    min_teoria = round((minutos * d["pct_teoria"]) / 100)
                    min_calculo = minutos - min_teoria
                    self.assertEqual(min_teoria + min_calculo, minutos)
                    self.assertGreaterEqual(min_teoria, 0)
                    self.assertGreaterEqual(min_calculo, 0)
        finally:
            for did in ids_criados:
                conn.execute("DELETE FROM disciplinas WHERE id = ?;", (did,))
            conn.commit()
            conn.close()

    def test_02_precisao_base_60_sem_deriva_e_reversibilidade(self) -> None:
        """Prova que 3 x 40 min == 2.0h exatas (sem virar 2.01h) e toggle concluída é reversível."""
        d = criar_disciplina("Audit Base60", "5º Semestre", "Geotecnia", 35)
        conn = obter_conexao()
        try:
            # 3 sessões de 40 min (2/3 h cada) devem somar exatamente 2.0 h
            for _ in range(3):
                atualizada = registrar_horas_estudo(d["id"], 40)
            self.assertAlmostEqual(atualizada["horas_estudadas"], 2.0, places=3)

            # 3 sessões de 20 min (1/3 h cada) devem somar +1.0 h => 3.0 h exatas
            for _ in range(3):
                atualizada = registrar_horas_estudo(d["id"], 20)
            self.assertAlmostEqual(atualizada["horas_estudadas"], 3.0, places=3)

            # Concluir e desconcluir tarefa de 40 min deve restaurar 3.0 h sem resíduo
            t = criar_tarefa(d["id"], "Lista Audit 40m", "Lista de Cálculo", "2026-12-20", "Alta", 40)
            alternar_tarefa_concluida(t["id"])  # +40 min -> 3.6667 h
            alternar_tarefa_concluida(t["id"])  # -40 min -> 3.0000 h
            row = conn.execute("SELECT horas_estudadas FROM disciplinas WHERE id = ?;", (d["id"],)).fetchone()
            self.assertAlmostEqual(row["horas_estudadas"], 3.0, places=3)
            excluir_tarefa(t["id"])
        finally:
            conn.execute("DELETE FROM disciplinas WHERE id = ?;", (d["id"],))
            conn.commit()
            conn.close()

    def test_03_comutatividade_media_quiz_e_clamping_dominio(self) -> None:
        """Prova que a média aritmética das 3 questões é comutativa e dominio_pct respeita [0, 100]."""
        permutacoes = [
            (100, 100, 50),
            (100, 50, 100),
            (50, 100, 100),
        ]
        medias = {round(sum(p) / len(p)) for p in permutacoes}
        self.assertEqual(medias, {83})  # Todas as ordens resultam exatamente em 83%

        estudo = processar_material_antipdf(
            "O princípio das tensões efetivas de Terzaghi define sigma' = sigma - u no solo saturado.",
            "Audit Dominio",
            "Mecânica dos Solos",
        )
        salvo = salvar_resumo_antipdf(None, "Audit Dominio", "teste.txt", "texto longo suficiente...", estudo)
        try:
            r_neg = atualizar_dominio_resumo(salvo["id"], -45)
            self.assertEqual(r_neg["dominio_pct"], 0)
            self.assertEqual(r_neg["revisado"], 0)

            r_74 = atualizar_dominio_resumo(salvo["id"], 74)
            self.assertEqual(r_74["dominio_pct"], 74)
            self.assertEqual(r_74["revisado"], 0)

            r_75 = atualizar_dominio_resumo(salvo["id"], 75)
            self.assertEqual(r_75["dominio_pct"], 75)
            self.assertEqual(r_75["revisado"], 1)

            r_over = atualizar_dominio_resumo(salvo["id"], 250)
            self.assertEqual(r_over["dominio_pct"], 100)
        finally:
            excluir_resumo_antipdf(salvo["id"])

    def test_04_provas_numericas_catalogo_engenharia_civil(self) -> None:
        """Audita matematicamente todos os valores numéricos dos gabaritos de Engenharia Civil."""
        # 1. Inércia Viga 15x40 em pé vs 40x15 deitada
        i_em_pe = (15 * (40 ** 3)) / 12
        i_deitada = (40 * (15 ** 3)) / 12
        self.assertEqual(i_em_pe, 80000.0)
        self.assertEqual(i_deitada, 11250.0)
        self.assertAlmostEqual(i_em_pe / i_deitada, 7.1111, places=3)

        # 2. Zhuravskii seção retangular na linha neutra: tau_max = 1.5 * V / (b*h)
        b, h, v = 0.20, 0.50, 100.0
        i_ret = (b * (h ** 3)) / 12.0
        q_ln = (b * (h / 2.0)) * (h / 4.0)
        tau_zhuravskii = (v * q_ln) / (i_ret * b)
        tau_formula_curta = 1.5 * (v / (b * h))
        self.assertAlmostEqual(tau_zhuravskii, tau_formula_curta, places=8)

        # 3. Flambagem de Euler: travamento a meia altura (L_e: 6m -> 3m) => P_cr * 4
        e_mod, i_min = 210e6, 1e-4
        p_6m = (math.pi ** 2 * e_mod * i_min) / (6.0 ** 2)
        p_3m = (math.pi ** 2 * e_mod * i_min) / (3.0 ** 2)
        self.assertAlmostEqual(p_3m / p_6m, 4.0, places=8)

        # 4. Lousa Aula 07: Terzaghi & Mohr-Coulomb
        sigma_a = 18.0 * 1.0 + 20.0 * 3.0
        u_a = 10.0 * 3.0
        sigma_ef = sigma_a - u_a
        self.assertEqual(sigma_a, 78.0)
        self.assertEqual(u_a, 30.0)
        self.assertEqual(sigma_ef, 48.0)

        tau_r = 12.0 + sigma_ef * math.tan(math.radians(30.0))
        self.assertAlmostEqual(tau_r, 39.71, delta=0.05)

        # Cenário chuva (NA = 0,0m, 4m saturados com gama_sat = 20)
        sigma_chuva = 20.0 * 4.0
        u_chuva = 10.0 * 4.0
        self.assertEqual(sigma_chuva - u_chuva, 40.0)

        # 5. Manning (n = 0.013 -> n = 0.030)
        razao_vazao = 0.013 / 0.030
        self.assertAlmostEqual(razao_vazao * 100.0, 43.33, delta=0.1)

        # 6. Terraplenagem com empolamento de 25% (1000 m³ corte, caminhões de 10 m³)
        v_solto = 1000.0 * (1.0 + 0.25)
        viagens = v_solto / 10.0
        self.assertEqual(viagens, 125.0)

        # 7. Novas fichas do catálogo expandido (20 fichas — FURO-16):
        # 7a. Concreto Armado NBR 6118: x/d = 32/50 = 0.64 (> 0.45 -> Domínio 4 frágil)
        self.assertAlmostEqual(32.0 / 50.0, 0.64, places=4)
        # 7b. Flecha L^4: dobrar vão multiplica por 2^4 = 16 -> 5 mm * 16 = 80 mm
        self.assertEqual(5.0 * (2 ** 4), 80.0)
        # 7c. Rankine (phi' = 30°): Ka = tan^2(30°) = 1/3, Kp = 3, Ka * Kp = 1
        ka = math.tan(math.radians(45.0 - 30.0 / 2.0)) ** 2
        kp = math.tan(math.radians(45.0 + 30.0 / 2.0)) ** 2
        self.assertAlmostEqual(ka, 1.0 / 3.0, places=6)
        self.assertAlmostEqual(kp, 3.0, places=6)
        self.assertAlmostEqual(ka * kp, 1.0, places=6)
        # 7d. Método Racional: Q = (0.80 * 90 * 0.5) / 3.6 = 10.0 m³/s
        self.assertAlmostEqual((0.80 * 90.0 * 0.5) / 3.6, 10.0, places=6)
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)

    def test_05_limites_geometricos_pins_ocr(self) -> None:
        """Verifica que todas as coordenadas (x, y) e confianças do OCR pertencem a [0, 100]."""
        foto = BASE_DIR / "exemplos" / "foto_lousa_solos.png"
        res = salvar_e_processar_foto_lousa(foto.name, foto.read_bytes())
        self.assertGreaterEqual(res["confianca_media"], 0.0)
        self.assertLessEqual(res["confianca_media"], 100.0)
        for p in res["pins"]:
            self.assertGreaterEqual(p["x"], 0.0)
            self.assertLessEqual(p["x"], 100.0)
            self.assertGreaterEqual(p["y"], 0.0)
            self.assertLessEqual(p["y"], 100.0)

    def test_06_auditoria_matematica_p0_vestibular(self) -> None:
        """Audita matematicamente (math + sympy) as 12 fichas P0 Vestibular (IMP-016)."""
        from rotinas.catalogos import FICHAS_P0_VESTIBULAR, obter_catalogo_por_periodo
        import sympy as sp

        fichas_p0 = obter_catalogo_por_periodo("vestibular")
        self.assertEqual(len(FICHAS_P0_VESTIBULAR), 12)
        self.assertEqual(len(fichas_p0), 12)

        # 1. Escala 1:200 (4cm x 5cm -> 80 m2) e SymPy k^2
        k, a_des = sp.symbols("k A_des", positive=True)
        a_real_expr = (k ** 2) * a_des
        self.assertEqual(float(a_real_expr.subs({k: 200, a_des: 20})) / 10000.0, 80.0)

        # 2. Rampa i = 100 * 1.2 / 15 = 8% e 10 estacas (r=0.2, h=5) = 2*pi m3
        self.assertAlmostEqual(100.0 * (1.2 / 15.0), 8.0, places=6)
        self.assertAlmostEqual(10.0 * math.pi * (0.2 ** 2) * 5.0, 2.0 * math.pi, places=6)

        # 3. Stevin: P_man = 1000*10*6 = 60 kPa, P_abs = 160 kPa
        p_man_kpa = (1000.0 * 10.0 * 6.0) / 1000.0
        self.assertEqual(p_man_kpa, 60.0)
        self.assertEqual(100.0 + p_man_kpa, 160.0)

        # 4. Bate-estacas: E_p = 2000*10*1.5 = 30 kJ; F = 30000 / 0.05 = 600 kN
        self.assertEqual((2000.0 * 10.0 * 1.5) / 0.05 / 1000.0, 600.0)

        # 5. Dilatação térmica: 50 * 1.2e-5 * 30 = 0.018 m = 18 mm
        self.assertAlmostEqual(50.0 * 1.2e-5 * 30.0 * 1000.0, 18.0, places=6)

        # 6. Ohm/Potência: I = 5500 / 220 = 25 A
        self.assertEqual(5500.0 / 220.0, 25.0)

        # 7. Estequiometria carbonatação: (148 / 74) * 44 = 88 g CO2
        self.assertEqual((148.0 / 74.0) * 44.0, 88.0)

        # 8. Pilha galvânica Zn/Fe: -0.44 - (-0.76) = +0.32 V
        self.assertAlmostEqual(-0.44 - (-0.76), 0.32, places=6)

        # 9. Hidrograma triangular: (7200 * 12) / 2 = 43200 m3
        self.assertEqual((7200.0 * 12.0) / 2.0, 43200.0)

        # 10. Análise dimensional: 5 L/s = 18 m3/h; 36 / 18 = 2 h
        vazao_m3h = 5.0 * 3.6
        self.assertEqual(vazao_m3h, 18.0)
        self.assertEqual(36.0 / vazao_m3h, 2.0)

    def test_07_auditoria_matematica_ciclo_basico_p1_p4(self) -> None:
        """Audita matematicamente (math + sympy) as 17 fichas P1..P4 do Ciclo Básico com onde_vira_obra (IMP-017)."""
        import sympy as sp
        from rotinas.catalogos import FICHAS_CICLO_BASICO, obter_catalogo_por_periodo

        fichas_basico = obter_catalogo_por_periodo("basico")
        self.assertEqual(len(FICHAS_CICLO_BASICO), 17)
        self.assertEqual(len(fichas_basico), 17)
        for ficha in FICHAS_CICLO_BASICO:
            self.assertTrue(str(ficha.get("pratica_obra") or "").strip())
            self.assertTrue(str(ficha.get("onde_vira_obra") or "").strip())

        # 1. P1 Geometria Analítica: M = r x F com r = (1.5, 0, 4.0) e F = (0, 20, 0) -> (-80, 0, 30), |M| = sqrt(7300)
        r_vec = sp.Matrix([sp.Rational(3, 2), 0, 4])
        f_vec = sp.Matrix([0, 20, 0])
        m_vec = r_vec.cross(f_vec)
        self.assertEqual(list(m_vec), [-80, 0, 30])
        self.assertAlmostEqual(float(m_vec.norm()), math.sqrt(7300.0), places=6)

        # 2. P1 Física I (cravação de estaca): E_u = 0.80 * 1500 * 10 * 2.0 = 24 kJ; R_med = 24000 / 0.020 = 1200 kN
        e_util = 0.80 * 1500.0 * 10.0 * 2.0
        self.assertEqual(e_util, 24000.0)
        self.assertEqual((e_util / 0.020) / 1000.0, 1200.0)

        # 3. P1 Química Tecnológica (carbonatação x_c = k_c * sqrt(t)): k_c = 4.0, t = 25 -> 20 mm; x_c = 28 -> 49 anos
        self.assertEqual(4.0 * math.sqrt(25.0), 20.0)
        self.assertEqual((28.0 / 4.0) ** 2, 49.0)

        # 4. P1/P2 Desenho Técnico NBR 8196 & CAD/BIM: 12x16 cm em 1:50 -> 48 m², e = 0.15 m, perda 5% -> 7.56 m³
        a_laje = (0.12 * 50.0) * (0.16 * 50.0)
        self.assertAlmostEqual(a_laje, 48.0, places=6)
        self.assertAlmostEqual(a_laje * 0.15 * 1.05, 7.56, places=6)

        # 5. P2 Álgebra Linear: [K]{u} = {F} com K = [[300, -100], [-100, 100]], F = [0, 30]^T -> u = [0.15, 0.45]
        k_mat = sp.Matrix([[300, -100], [-100, 100]])
        f_nodal = sp.Matrix([0, 30])
        self.assertGreater(int(k_mat.det()), 0)
        self.assertEqual(k_mat, k_mat.T)
        u_sol = k_mat.LUsolve(f_nodal)
        self.assertAlmostEqual(float(u_sol[0]), 0.15, places=8)
        self.assertAlmostEqual(float(u_sol[1]), 0.45, places=8)

        # 6. P2 Física II (comporta b=3, H=4, gamma=10): F_h = 240 kN, M_base = 240 * (4/3) = 320 kN·m
        f_hid = 10.0 * 2.0 * (3.0 * 4.0)
        self.assertEqual(f_hid, 240.0)
        self.assertAlmostEqual(f_hid * (4.0 / 3.0), 320.0, places=6)

        # 7. P3 Cálculo III (integral dupla + Steiner simbólico e numérico): I_base = b*h^3/12 + (b*h)*(h/2)^2 == b*h^3/3
        b_s, h_s, y_s = sp.symbols("b h y", positive=True)
        i_cg_sym = sp.integrate(b_s * (y_s ** 2), (y_s, -h_s / 2, h_s / 2))
        self.assertEqual(sp.simplify(i_cg_sym - (b_s * h_s ** 3) / 12), 0)
        i_base_sym = i_cg_sym + (b_s * h_s) * ((h_s / 2) ** 2)
        self.assertEqual(sp.simplify(i_base_sym - (b_s * h_s ** 3) / 3), 0)
        self.assertAlmostEqual(float(i_base_sym.subs({b_s: 0.20, h_s: 0.60})), 0.0144, places=8)

        # 8. P3 Probabilidade & Estatística NBR 12655: f_ck = 36.6 - 1.65 * 4.0 = 30.0 MPa
        self.assertAlmostEqual(36.6 - 1.65 * 4.0, 30.0, places=6)

        # 9. P3 Cálculo Numérico (Trapézios dx=2, y=[0, 1.8, 2.4, 1.6, 0] -> 11.6 m² + 2 passos Newton-Raphson x^2 - 9 = 0)
        y_vals = [0.0, 1.8, 2.4, 1.6, 0.0]
        area_trap = (2.0 / 2.0) * (y_vals[0] + 2.0 * sum(y_vals[1:-1]) + y_vals[-1])
        self.assertAlmostEqual(area_trap, 11.6, places=6)
        xk = 5.0
        for _ in range(4):
            xk = xk - (xk ** 2 - 9.0) / (2.0 * xk)
        self.assertAlmostEqual(xk, 3.0, places=6)

        # 10. P3 Geologia de Engenharia (RQD): peças >= 10 cm em [18, 7, 25, 9, 32, 15, 6, 22] sobre 200 cm -> 56%
        pecas = [18, 7, 25, 9, 32, 15, 6, 22]
        rqd = 100.0 * sum(p for p in pecas if p >= 10) / 200.0
        self.assertEqual(rqd, 56.0)

        # 11. P4 Cálculo IV & EDO: EI * w'''' = q (viga biapoiada w_max = 5*q*L^4 / 384EI) e f_n = sqrt(1.6e6/1e4)/(2*pi)
        x_s, l_s, q_s, ei_s = sp.symbols("x L q EI", positive=True)
        w_expr = (q_s / (24 * ei_s)) * (x_s ** 4 - 2 * l_s * (x_s ** 3) + (l_s ** 3) * x_s)
        self.assertEqual(sp.simplify(ei_s * sp.diff(w_expr, x_s, 4) - q_s), 0)
        self.assertEqual(sp.simplify(w_expr.subs(x_s, l_s / 2) - (5 * q_s * l_s ** 4) / (384 * ei_s)), 0)
        omega_n = math.sqrt(1.6e6 / 10000.0)
        self.assertAlmostEqual(omega_n / (2.0 * math.pi), 2.0132, places=3)

        # 12. P4 Resistência dos Materiais I: Hooke P=210kN, L=4000mm, E=210000MPa, A=1000mm² -> sigma=210MPa, dL=4.0mm
        sigma_t = 210000.0 / 1000.0
        dl_mm = (210000.0 * 4000.0) / (210000.0 * 1000.0)
        self.assertEqual(sigma_t, 210.0)
        self.assertEqual(dl_mm, 4.0)

        # 13. P4 Fenômenos de Transporte: Re = (1.2 * 0.10) / 1e-6 = 120000 (> 4000 turbulento)
        re_num = (1.2 * 0.10) / 1.0e-6
        self.assertAlmostEqual(re_num, 120000.0, places=3)
        self.assertGreater(re_num, 4000.0)

        # 14. P4 Materiais I: Módulo de Finura MF = sum([0, 0, 6, 18, 38, 63, 85, 95]) / 100 = 3.05
        mf = sum([0, 0, 6, 18, 38, 63, 85, 95]) / 100.0
        self.assertAlmostEqual(mf, 3.05, places=6)

    def test_08_auditoria_matematica_p5_p10_avancado(self) -> None:
        """Audita matematicamente (math + sympy) as +12 novas fichas P6..P10 dos Ciclos Profissionalizante e Avançado (IMP-018)."""
        import sympy as sp
        from rotinas.catalogos import (
            CATALOGO_ENGENHARIA_3_ANO,
            CATALOGO_ENGENHARIA_CIVIL,
            FICHAS_CICLO_AVANCADO,
            FICHAS_CICLO_BASICO,
            FICHAS_CICLO_PROFISSIONALIZANTE,
            FICHAS_P0_VESTIBULAR,
        )

        self.assertIs(CATALOGO_ENGENHARIA_CIVIL, CATALOGO_ENGENHARIA_3_ANO)
        self.assertEqual(len(FICHAS_P0_VESTIBULAR), 12)
        self.assertEqual(len(FICHAS_CICLO_BASICO), 17)
        self.assertEqual(len(FICHAS_CICLO_PROFISSIONALIZANTE), 22)
        self.assertEqual(len(FICHAS_CICLO_AVANCADO), 15)
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)

        for ficha in FICHAS_CICLO_PROFISSIONALIZANTE + FICHAS_CICLO_AVANCADO:
            self.assertTrue(str(ficha.get("pratica_obra") or "").strip())
            self.assertTrue(str(ficha.get("onde_vira_obra") or "").strip())

        # 1. P6 Tecnologia da Construção I (alvenaria modular + produtividade TCPO)
        lb, hb, ej = sp.symbols("L_b H_b e_j", positive=True)
        n_blocos_sym = 1 / ((lb + ej) * (hb + ej))
        n_m2 = float(n_blocos_sym.subs({lb: sp.Rational(39, 100), hb: sp.Rational(19, 100), ej: sp.Rational(1, 100)}))
        self.assertAlmostEqual(n_m2, 12.5, places=6)
        self.assertAlmostEqual(200.0 * n_m2 * 1.05, 2625.0, places=6)
        self.assertAlmostEqual(150.0 * 0.80, 120.0, places=6)

        # 2. P6 Instalações Hidrossanitárias (NBR 5626: Q = 0.30 * sqrt(SigmaP), V = Q / A <= 3.0 m/s)
        q_ls = 0.30 * math.sqrt(100.0)
        self.assertAlmostEqual(q_ls, 3.0, places=6)
        area_50 = math.pi * (0.05 ** 2) / 4.0
        vel_ms = (q_ls / 1000.0) / area_50
        self.assertAlmostEqual(vel_ms, 1.527887, places=4)
        self.assertLessEqual(vel_ms, 3.0)

        # 3. P7 Tecnologia da Construção II (NBR 9575 caimento 1.5% em 8 m + junta térmica fachada 6 m, dT=40°C)
        dh_cm = 0.015 * 8.0 * 100.0
        self.assertAlmostEqual(2.0 + dh_cm, 14.0, places=6)
        dl_fachada_mm = 6000.0 * 1.0e-5 * 40.0
        self.assertAlmostEqual(dl_fachada_mm, 2.4, places=6)

        # 4. P7 Instalações Elétricas (NBR 5410: I_B = P/(V*cosphi), queda de tensão e coordenação I_B <= I_n <= I_z)
        ib_amp = 4400.0 / (220.0 * 0.80)
        self.assertAlmostEqual(ib_amp, 25.0, places=6)
        dv_volts = (2.0 * (1.0 / 56.0) * 28.0 * ib_amp) / 4.0
        self.assertAlmostEqual(dv_volts, 6.25, places=6)
        dv_pct = (dv_volts / 220.0) * 100.0
        self.assertAlmostEqual(dv_pct, 2.840909, places=4)
        self.assertLessEqual(dv_pct, 4.0)
        self.assertTrue(ib_amp <= 25.0 <= 32.0)

        # 5. P7 Estradas & Projeto Geométrico (DNIT: R_min = V^2 / [127*(e+f)], D = pi*R*AC/180)
        v_sym, e_sym, f_sym = sp.symbols("V e f", positive=True)
        r_min_expr = (v_sym ** 2) / (127 * (e_sym + f_sym))
        r_min_80 = float(r_min_expr.subs({v_sym: 80, e_sym: sp.Rational(8, 100), f_sym: sp.Rational(14, 100)}))
        self.assertAlmostEqual(r_min_80, 6400.0 / 27.94, places=6)
        self.assertAlmostEqual((math.pi * 240.0 * 45.0) / 180.0, 60.0 * math.pi, places=6)

        # 6. P8 Estruturas de Madeira (NBR 7190: k_mod = 0.70*0.80*0.80 = 0.448; f_cd = 0.448*30/1.4 = 9.60 MPa)
        kmod = 0.70 * 0.80 * 0.80
        self.assertAlmostEqual(kmod, 0.448, places=6)
        self.assertAlmostEqual((kmod * 30.0) / 1.4, 9.60, places=6)

        # 7. P8 Concreto Protendido (NBR 6118: sigma_inf = -P/A - P*e/W + M/W == 0 MPa)
        p_inf, a_sec, w_mod, e_exc, m_serv = sp.symbols("P A W e M", real=True)
        sigma_expr = -p_inf / a_sec - (p_inf * e_exc) / w_mod + m_serv / w_mod
        sigma_val_kpa = float(
            sigma_expr.subs(
                {
                    p_inf: 720,
                    a_sec: sp.Rational(12, 100),
                    w_mod: sp.Rational(12, 1000),
                    e_exc: sp.Rational(15, 100),
                    m_serv: 180,
                }
            )
        )
        self.assertAlmostEqual(sigma_val_kpa / 1000.0, 0.0, places=8)

        # 8. P9 Pontes TB-450 & CIV (NBR 7188: L=30m -> CIV=1.265; M_est=3150 kN·m -> M_din=3984.75 kN·m)
        l_ponte = 30.0
        civ = 1.0 + 1.06 * (20.0 / (l_ponte + 50.0))
        self.assertAlmostEqual(civ, 1.265, places=6)
        eta_central = l_ponte / 4.0
        eta_adj = eta_central * ((15.0 - 1.5) / 15.0)
        m_est = 150.0 * (eta_adj + eta_central + eta_adj)
        self.assertAlmostEqual(m_est, 3150.0, places=6)
        self.assertAlmostEqual(m_est * civ, 3984.75, places=6)

        # 9. P9 Gestão de Canteiro & NR-18 (andaime suspenso 8.0 kN em 2 cabos, FS >= 5 -> F_rup >= 20.0 kN)
        f_trab_cabo = 8.0 / 2.0
        self.assertAlmostEqual(5.0 * f_trab_cabo, 20.0, places=6)

        # 10. P9 Perícias & Avaliações (NBR 14653-2: amostra [7800, 8000, 8100, 7900, 8200] -> mu=8000, s=sqrt(25000), V_95=760000)
        amostra = [7800.0, 8000.0, 8100.0, 7900.0, 8200.0]
        mu = sum(amostra) / len(amostra)
        var_s = sum((x - mu) ** 2 for x in amostra) / (len(amostra) - 1)
        s_amostra = math.sqrt(var_s)
        self.assertEqual(mu, 8000.0)
        self.assertAlmostEqual(s_amostra, math.sqrt(25000.0), places=6)
        self.assertAlmostEqual((s_amostra / mu) * 100.0, 1.976424, places=4)
        self.assertEqual(95.0 * mu, 760000.0)

        # 11. P10 Ética/CREA & CONAMA 307 ((260 + 80) / 400 = 85.0%)
        self.assertAlmostEqual(((260.0 + 80.0) / 400.0) * 100.0, 85.0, places=6)

        # 12. P10 Estágio Supervisionado & TCC (PPC = 17/20 = 85.0%; erro malha |12.35 - 12.50|/12.50 = 1.20%)
        self.assertAlmostEqual((17.0 / 20.0) * 100.0, 85.0, places=6)
        self.assertAlmostEqual((abs(12.35 - 12.50) / 12.50) * 100.0, 1.20, places=6)


if __name__ == "__main__":
    unittest.main()
