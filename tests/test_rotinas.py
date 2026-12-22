"""
Suíte de Testes Automatizados das Sub-rotinas da Prancheta Civil (IMP-002).
Isolada via `PRANCHETA_DADOS_DIR` temporário para nunca tocar em `dados/` reais (P1-2).

Executar com:
    Windows 11:   .venv\\Scripts\\python.exe -m unittest discover -s tests -v
    macOS/Linux:  .venv/bin/python -m unittest discover -s tests -v
"""

import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from pypdf import PdfReader  # type: ignore

from empacotar_windows import gerar_pacote_limpo
from rotinas.agente_estudo import processar_material_antipdf
from rotinas.banco_dados import (
    atualizar_dominio_resumo,
    excluir_resumo_antipdf,
    inicializar_banco,
    listar_disciplinas,
    listar_tarefas,
    obter_diretorio_dados,
    salvar_resumo_antipdf,
)
from rotinas.exportador_pdf import exportar_estudo_para_pdf
from rotinas.gerar_pdf_exemplo import garantir_pdf_exemplo
from rotinas.leitor_arquivos import (
    extrair_texto_arquivo,
    limpar_texto_academico,
    sanitizar_artefatos_cjk_ocr,
)
from rotinas.ocr_lousa import (
    eh_macos,
    garantir_binario_ocr,
    obter_diretorio_lousas,
    salvar_e_processar_foto_lousa,
    segmentar_quadros_multicolunas_ocr,
)


class TestRotinasPranchetaCivil(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_anterior = os.environ.get("PRANCHETA_DADOS_DIR")
        cls._tmp_dados = tempfile.TemporaryDirectory()
        os.environ["PRANCHETA_DADOS_DIR"] = cls._tmp_dados.name
        inicializar_banco()
        garantir_pdf_exemplo()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._env_anterior is None:
            os.environ.pop("PRANCHETA_DADOS_DIR", None)
        else:
            os.environ["PRANCHETA_DADOS_DIR"] = cls._env_anterior
        cls._tmp_dados.cleanup()

    def test_01_isolamento_dados_e_grade_inicial(self) -> None:
        self.assertEqual(obter_diretorio_dados(), Path(self._tmp_dados.name).resolve())
        disciplinas = listar_disciplinas()
        self.assertGreaterEqual(len(disciplinas), 7)
        tarefas = listar_tarefas()
        self.assertGreaterEqual(len(tarefas), 1)

    def test_02_extracao_pdf_mediacao_e_exportacao_pdf(self) -> None:
        pdf_path = BASE_DIR / "exemplos" / "aula_mecanica_solos_tensoes.pdf"
        info = extrair_texto_arquivo(pdf_path.name, pdf_path.read_bytes())
        self.assertIn("Terzaghi", str(info["texto"]))

        estudo = processar_material_antipdf(
            texto=str(info["texto"]),
            titulo="Teste Terzaghi & Exportação",
            disciplina_nome="Mecânica dos Solos I e II",
            pct_teoria=35,
            pct_calculo=65,
        )
        salvo = salvar_resumo_antipdf(
            disciplina_id=3,
            titulo="Teste Terzaghi & Exportação",
            origem_arquivo="aula_mecanica_solos_tensoes.pdf",
            texto_original=str(info["texto"]),
            resultado_estudo=estudo,
        )
        pdf_exportado = exportar_estudo_para_pdf(salvo)
        self.assertTrue(pdf_exportado.startswith(b"%PDF-1.4"))
        leitor = PdfReader(io.BytesIO(pdf_exportado))
        self.assertGreaterEqual(len(leitor.pages), 1)
        texto_pdf = "\n".join(p.extract_text() or "" for p in leitor.pages)
        self.assertIn("PRANCHETA CIVIL", texto_pdf)
        excluir_resumo_antipdf(salvo["id"])

    def test_03_rapidocr_padrao_e_limpeza_de_foto_ao_excluir(self) -> None:
        """Verifica RapidOCR como padrão e exclusão da imagem ao remover o estudo (P2-6)."""
        foto_path = BASE_DIR / "exemplos" / "foto_lousa_solos.png"
        ocr_res = salvar_e_processar_foto_lousa(foto_path.name, foto_path.read_bytes())
        self.assertIn("RapidOCR", ocr_res["motor"])
        self.assertGreater(ocr_res["confianca_media"], 80.0)

        arq_salvo = obter_diretorio_lousas() / ocr_res["arquivo_salvo"]
        self.assertTrue(arq_salvo.is_file())

        estudo = processar_material_antipdf(
            texto=ocr_res["texto"],
            titulo="Teste Lousa RapidOCR",
            disciplina_nome="Mecânica dos Solos I e II",
        )
        salvo = salvar_resumo_antipdf(
            disciplina_id=3,
            titulo="Teste Lousa RapidOCR",
            origem_arquivo="foto_lousa_solos.png",
            texto_original=ocr_res["texto"],
            resultado_estudo=estudo,
            tipo_fonte="lousa",
            url_imagem=ocr_res["url_imagem"],
            ocr_meta=ocr_res,
            flag_prova=1,
        )
        atualizado = atualizar_dominio_resumo(salvo["id"], 92)
        self.assertEqual(atualizado["dominio_pct"], 92)

        excluir_resumo_antipdf(salvo["id"])
        self.assertFalse(arq_salvo.exists(), "A foto associada deve ser apagada ao excluir o estudo")

    def test_04_compatibilidade_windows_win32_sem_swift(self) -> None:
        """Simula Windows 11 (win32) e garante que Swift nunca é chamado e RapidOCR responde."""
        foto_path = BASE_DIR / "exemplos" / "foto_lousa_solos.png"
        with patch.object(sys, "platform", "win32"):
            self.assertFalse(eh_macos())
            with self.assertRaises(RuntimeError):
                garantir_binario_ocr()

            ocr_win = salvar_e_processar_foto_lousa(
                foto_path.name,
                foto_path.read_bytes(),
                motor_preferido="apple_vision",
            )
            self.assertIn("RapidOCR", ocr_win["motor"])
            self.assertGreater(ocr_win["confianca_media"], 80.0)

    def test_05_empacotamento_zip_limpo_com_commit_txt(self) -> None:
        """Gera zip em pasta temporária (sem tocar dist/) e valida exclusões e COMMIT.txt."""
        zip_temp = Path(self._tmp_dados.name) / "pacote_win11_teste.zip"
        zip_path = gerar_pacote_limpo(destino_zip=zip_temp)
        self.assertTrue(zip_path.exists())

        with zipfile.ZipFile(zip_path, "r") as zf:
            nomes = zf.namelist()
            commit_txt = zf.read("prancheta-civil/COMMIT.txt").decode("utf-8").strip()

        self.assertTrue(len(commit_txt) >= 7)
        self.assertIn("prancheta-civil/app.py", nomes)
        self.assertIn("prancheta-civil/iniciar_windows.bat", nomes)
        self.assertIn("prancheta-civil/iniciar_windows.ps1", nomes)
        self.assertIn("prancheta-civil/requirements.txt", nomes)
        self.assertIn("prancheta-civil/rotinas/exportador_pdf.py", nomes)

        proibidos = (
            "estudos_civil.db",
            "/lousas/",
            "/.venv/",
            "/bin/",
            ".DS_Store",
            "AGENTS.md",
            "mockup.html",
            ".swift",
            "/deploy/",
            "/.sdd/",
            "/_sdd/",
            "/.githooks/",
            "/scripts/",
        )
        for arq in nomes:
            for proibido in proibidos:
                self.assertNotIn(proibido, arq, f"Item proibido encontrado no zip: {arq}")

    def test_06_compressao_jpeg_e_buffer_rotativo_fifo(self) -> None:
        """Valida gravação compactada em .jpg e descarte FIFO preservando resumo e texto OCR."""
        from unittest import mock
        from rotinas.banco_dados import obter_resumo_por_id
        from rotinas.ocr_lousa import obter_status_buffer_fotos

        foto_path = BASE_DIR / "exemplos" / "foto_lousa_solos.png"
        lousas_dir = obter_diretorio_lousas()
        with mock.patch.dict(os.environ, {"PRANCHETA_MAX_FOTOS_BUFFER": "2"}):
            ids = []
            arquivos = []
            for idx in range(3):
                ocr = salvar_e_processar_foto_lousa(f"lousa_buf_{idx}.png", foto_path.read_bytes())
                self.assertTrue(ocr["arquivo_salvo"].endswith(".jpg"))
                est = processar_material_antipdf(ocr["texto"], f"Lousa Buffer {idx}", "Mecânica dos Solos")
                salvo = salvar_resumo_antipdf(
                    disciplina_id=1,
                    titulo=f"Lousa Buffer {idx}",
                    origem_arquivo="Teste Buffer",
                    texto_original=ocr["texto"],
                    resultado_estudo=est,
                    tipo_fonte="lousa",
                    url_imagem=ocr["url_imagem"],
                    ocr_meta={"confianca_media": ocr["confianca_media"]},
                )
                ids.append(salvo["id"])
                arquivos.append(lousas_dir / ocr["arquivo_salvo"])

            # A 1ª foto (mais antiga) deve ter sido descartada do disco, mas o estudo e texto OCR seguem íntegros
            self.assertFalse(arquivos[0].exists())
            self.assertTrue(arquivos[1].exists())
            self.assertTrue(arquivos[2].exists())

            antigo = obter_resumo_por_id(ids[0])
            self.assertIsNotNone(antigo)
            self.assertEqual(antigo["url_imagem"], "")
            self.assertGreater(len(antigo["texto_original_trecho"]), 30)
            self.assertGreater(len(antigo["resumo_direto"]), 0)

            status = obter_status_buffer_fotos()
            self.assertTrue(status["ativo"])
            self.assertEqual(status["limite"], 2)

    def test_07_ocr_multicolunas_3_quadros_e_limpeza_cjk(self) -> None:
        """IMP-018b (BUG-16 & BUG-19): segmentação por vales de projeção X (3 quadros vs coluna única) e sanitização CJK."""
        import re

        # 1. Lousa panorâmica com 3 quadros lado a lado na mesma altura Y
        linhas_3_quadros = [
            {"texto": "TENSÕES EFETIVAS", "confianca": 0.96, "x": 14.0, "y": 18.0, "x_min_pct": 5.0, "x_max_pct": 24.0},
            {"texto": "sigma' = sigma - u", "confianca": 0.95, "x": 14.5, "y": 40.0, "x_min_pct": 5.5, "x_max_pct": 24.5},
            {"texto": "u = gamma_w * h_w", "confianca": 0.94, "x": 15.0, "y": 62.0, "x_min_pct": 6.0, "x_max_pct": 25.0},
            {"texto": "EXERCÍCIO DE AULA", "confianca": 0.97, "x": 50.0, "y": 18.5, "x_min_pct": 39.0, "x_max_pct": 61.0},
            {"texto": "Calcular sigma' em z = 4 m", "confianca": 0.95, "x": 50.0, "y": 40.5, "x_min_pct": 38.5, "x_max_pct": 61.5},
            {"texto": "gamma = 19 kN/m3", "confianca": 0.93, "x": 49.5, "y": 62.5, "x_min_pct": 40.0, "x_max_pct": 60.0},
            {"texto": "AVISOS DA SEMANA", "confianca": 0.96, "x": 84.0, "y": 19.0, "x_min_pct": 74.0, "x_max_pct": 94.0},
            {"texto": "Prova P1 dia 28/10 às 14h", "confianca": 0.95, "x": 84.5, "y": 41.0, "x_min_pct": 73.5, "x_max_pct": 95.0},
            {"texto": "Monitoria sexta 18h", "confianca": 0.94, "x": 84.0, "y": 63.0, "x_min_pct": 74.5, "x_max_pct": 93.5},
        ]
        ordenadas, texto_3q, total_quadros = segmentar_quadros_multicolunas_ocr(linhas_3_quadros)
        self.assertEqual(total_quadros, 3)
        self.assertEqual(len(ordenadas), 9)
        self.assertIn("[Quadro 1]", texto_3q)
        self.assertIn("[Quadro 2]", texto_3q)
        self.assertIn("[Quadro 3]", texto_3q)
        # Garante leitura vertical completa de cada quadro sem misturar linhas horizontalmente
        idx_q1_fim = texto_3q.index("u = gamma_w * h_w")
        idx_q2_ini = texto_3q.index("[Quadro 2]")
        idx_q2_fim = texto_3q.index("gamma = 19 kN/m3")
        idx_q3_ini = texto_3q.index("[Quadro 3]")
        self.assertLess(idx_q1_fim, idx_q2_ini)
        self.assertLess(idx_q2_fim, idx_q3_ini)

        # 2. Foto de coluna única larga não deve criar divisórias falsas
        linhas_coluna_unica = [
            {"texto": "FLEXÃO SIMPLES EM VIGAS DE CONCRETO ARMADO", "confianca": 0.98, "x": 48.0, "y": 16.0, "x_min_pct": 8.0, "x_max_pct": 88.0},
            {"texto": "Equilíbrio da seção retangular no Domínio 3 (NBR 6118)", "confianca": 0.97, "x": 47.0, "y": 35.0, "x_min_pct": 9.0, "x_max_pct": 86.0},
            {"texto": "Md = 0.68 * b * x * fcd * (d - 0.4 * x)", "confianca": 0.96, "x": 45.0, "y": 55.0, "x_min_pct": 10.0, "x_max_pct": 80.0},
            {"texto": "Verificação de dutibilidade x/d <= 0.45", "confianca": 0.96, "x": 44.0, "y": 74.0, "x_min_pct": 10.0, "x_max_pct": 78.0},
        ]
        _, texto_1q, total_1q = segmentar_quadros_multicolunas_ocr(linhas_coluna_unica)
        self.assertEqual(total_1q, 1)
        self.assertNotIn("[Quadro 1]", texto_1q)

        # 3. Limpeza determinística de ideogramas CJK alucinados pelo PP-OCRv4 (BUG-19)
        bruto_cjk = "σ' = σ 一 u 个 25 kPa · τ = c' + σ' tan 中' 米 1.15 △h ＇ 漢字測試"
        limpo = limpar_texto_academico(sanitizar_artefatos_cjk_ocr(bruto_cjk))
        self.assertIn("—", limpo)
        self.assertIn("↑", limpo)
        self.assertIn("φ'", limpo)
        self.assertIn("*", limpo)
        self.assertIn("Δh", limpo)
        self.assertIn("'", limpo)
        self.assertIsNone(re.search(r"[\u4e00-\u9fff]", limpo))

    def test_08_seed_zero_horas_e_reset_seguro_banco_horas(self) -> None:
        """IMP-018d (RN-041): bancos novos iniciam com 0.0h e zerar_horas_disciplinas preserva estudos e tarefas."""
        from rotinas.banco_dados import (
            listar_resumos_antipdf,
            registrar_horas_estudo,
            zerar_horas_disciplinas,
        )

        with tempfile.TemporaryDirectory(prefix="prancheta_seed_zero_") as tmp_novo:
            ant = os.environ.get("PRANCHETA_DADOS_DIR")
            os.environ["PRANCHETA_DADOS_DIR"] = tmp_novo
            try:
                inicializar_banco()
                discs_iniciais = listar_disciplinas()
                self.assertGreaterEqual(len(discs_iniciais), 7)
                self.assertTrue(all(float(d["horas_estudadas"]) == 0.0 for d in discs_iniciais))

                d0_id = int(discs_iniciais[0]["id"])
                d1_id = int(discs_iniciais[1]["id"])
                registrar_horas_estudo(d0_id, 90)  # 1.5h
                registrar_horas_estudo(d1_id, 120)  # 2.0h

                est = processar_material_antipdf(
                    texto="Equilíbrio de viga isostática biapoiada sob carga distribuída q = 12 kN/m e vão L = 5 m.",
                    disciplina_nome=discs_iniciais[0]["nome"],
                    titulo="Viga Biapoiada Teste Horas",
                )
                salvar_resumo_antipdf(
                    disciplina_id=d0_id,
                    titulo="Viga Biapoiada Teste Horas",
                    origem_arquivo="viga.txt",
                    texto_original="Equilíbrio de viga isostática biapoiada.",
                    resultado_estudo=est,
                )
                qtd_tarefas_antes = len(listar_tarefas())
                qtd_resumos_antes = len(listar_resumos_antipdf())

                # Reset individual de d0
                res_ind = zerar_horas_disciplinas(d0_id)
                self.assertEqual(res_ind["escopo"], "disciplina")
                self.assertEqual(float(res_ind["disciplina"]["horas_estudadas"]), 0.0)
                por_id = {int(d["id"]): d for d in res_ind["disciplinas"]}
                self.assertEqual(float(por_id[d1_id]["horas_estudadas"]), 2.0)

                # ID inexistente lança LookupError
                with self.assertRaises(LookupError):
                    zerar_horas_disciplinas(999999)

                # Reset global zera todas sem apagar nenhum estudo ou tarefa
                res_all = zerar_horas_disciplinas(None)
                self.assertEqual(res_all["escopo"], "todas")
                self.assertTrue(all(float(d["horas_estudadas"]) == 0.0 for d in res_all["disciplinas"]))
                self.assertEqual(len(listar_tarefas()), qtd_tarefas_antes)
                self.assertEqual(len(listar_resumos_antipdf()), qtd_resumos_antes)
            finally:
                if ant is None:
                    os.environ.pop("PRANCHETA_DADOS_DIR", None)
                else:
                    os.environ["PRANCHETA_DADOS_DIR"] = ant

    def test_09_ocr_3_colunas_cabecalho_largo_vale_1_e_delta_merge_v31_outbox(self) -> None:
        """IMP-019 (RN-043): OCR 3 colunas com cabeçalho largo (> 45%) + vale <= 1 e Delta-Merge v3.1 (sync_uuid, tombstones, v3.0, outbox_lousas)."""
        import base64
        from rotinas.banco_dados import (
            atualizar_dominio_resumo,
            criar_tarefa,
            excluir_tarefa,
            exportar_backup_v3,
            exportar_pacote_sync_v31,
            listar_resumos_antipdf,
            mesclar_pacote_sincronizacao_v31,
        )

        # 1. OCR 3 colunas com cabeçalho panorâmico largo (> 45%) + 1 caixa ruidosa no 2º divisor (hist == 1)
        linhas_panoramicas = [
            # Cabeçalho largo atravessando 84% da lousa (x_max - x_min = 84.0 > 45.0)
            {
                "texto": "ENGENHARIA CIVIL — AULA 08: CISALHAMENTO E TORÇÃO EM VIGAS (ABNT NBR 6118)",
                "confianca": 0.98,
                "x": 18.0,
                "y": 14.0,
                "x_min_pct": 6.0,
                "x_max_pct": 90.0,
            },
            # Quadro 1 (x ~ 14%)
            {"texto": "1. Modelo I de Ritter-Morsch", "confianca": 0.96, "x": 14.0, "y": 28.0, "x_min_pct": 5.0, "x_max_pct": 24.0},
            {"texto": "VRd2 = 0.27 * alpha_v2 * fcd * bw * d", "confianca": 0.95, "x": 14.5, "y": 46.0, "x_min_pct": 5.0, "x_max_pct": 25.0},
            {"texto": "Vc0 = 0.6 * fctd * bw * d", "confianca": 0.94, "x": 15.0, "y": 64.0, "x_min_pct": 6.0, "x_max_pct": 24.0},
            # Quadro 2 (x ~ 50%) — divisor 1 em [26..36] tem hist == 0
            {"texto": "2. Armadura Transversal", "confianca": 0.97, "x": 49.0, "y": 29.0, "x_min_pct": 38.0, "x_max_pct": 60.0},
            {"texto": "Vsw = (Asw / s) * 0.9 * d * fywd", "confianca": 0.95, "x": 50.0, "y": 47.0, "x_min_pct": 38.5, "x_max_pct": 61.0},
            # Caixa ligeiramente estendida invadindo o divisor 2 [62..72] (gerando hist == 1 <= 1, largura <= 45%)
            {"texto": "Espaçamento máx s <= 0.6d <= 30 cm ->", "confianca": 0.92, "x": 52.0, "y": 66.0, "x_min_pct": 39.0, "x_max_pct": 74.0},
            # Quadro 3 (x ~ 84%)
            {"texto": "3. Exercício e Avisos", "confianca": 0.96, "x": 84.0, "y": 29.5, "x_min_pct": 75.0, "x_max_pct": 94.0},
            {"texto": "Dado Vsd = 185 kN, bw = 20 cm, d = 45 cm", "confianca": 0.95, "x": 84.5, "y": 48.0, "x_min_pct": 74.5, "x_max_pct": 95.0},
            {"texto": "Prova P2 dia 18/11", "confianca": 0.94, "x": 84.0, "y": 67.0, "x_min_pct": 75.0, "x_max_pct": 93.0},
        ]
        _, texto_pan, total_q_pan = segmentar_quadros_multicolunas_ocr(linhas_panoramicas)
        self.assertEqual(total_q_pan, 3)
        self.assertIn("[Quadro 1]", texto_pan)
        self.assertIn("[Quadro 2]", texto_pan)
        self.assertIn("[Quadro 3]", texto_pan)
        self.assertIn("ENGENHARIA CIVIL — AULA 08", texto_pan)

        # 2. Delta-Merge v3.1: sync_uuid, conflito atualizado_em UTC, tombstones, v3.0 e outbox_lousas RapidOCR
        discs = listar_disciplinas()
        d0 = discs[0]
        self.assertTrue(bool(d0.get("sync_uuid")))
        self.assertTrue(bool(d0.get("atualizado_em")))

        tar_local = criar_tarefa(int(d0["id"]), "Lista Delta-Merge Local", "Lista", "2026-12-28")
        tar_apagar = criar_tarefa(int(d0["id"]), "Tarefa Que Será Apagada no Celular", "Estudo", "2026-12-29")

        est_local = processar_material_antipdf(
            texto="Verificação de punção em lajes cogumelo conforme ABNT NBR 6118 (contorno crítico C').",
            disciplina_nome=d0["nome"],
            titulo="Punção em Lajes NBR 6118",
        )
        res_salvo = salvar_resumo_antipdf(
            disciplina_id=int(d0["id"]),
            titulo="Punção em Lajes NBR 6118",
            origem_arquivo="puncao.txt",
            texto_original="Verificação de punção em lajes.",
            resultado_estudo=est_local,
        )
        atualizar_dominio_resumo(int(res_salvo["id"]), 85)

        pacote_pc = exportar_pacote_sync_v31()
        self.assertEqual(pacote_pc["versao_schema"], "3.1")
        self.assertGreaterEqual(len(pacote_pc["glossario"]), 48)

        # Simula pacote vindo do celular:
        # - atualiza tarefa existente com timestamp UTC mais recente e concluida=1
        # - cria nova tarefa offline no celular
        # - exclui tar_apagar via tombstone
        # - envia anotação nova no estudo com dominio_pct=0 (PC deve preservar MAX 85%!)
        # - envia 1 foto de lousa no outbox_lousas para processamento RapidOCR local
        foto_lousa_path = Path(__file__).resolve().parent.parent / "exemplos" / "foto_lousa_solos.png"
        b64_lousa = base64.b64encode(foto_lousa_path.read_bytes()).decode("ascii")

        pacote_mobile = {
            "versao_schema": "3.1",
            "tombstones": [
                {
                    "entidade": "tarefa",
                    "sync_uuid": tar_apagar["sync_uuid"],
                    "apagado_em": "2099-01-01T12:00:00Z",
                }
            ],
            "disciplinas": [],
            "tarefas": [
                {
                    **tar_local,
                    "titulo": "Lista Delta-Merge Editada no Celular",
                    "concluida": 1,
                    "atualizado_em": "2099-01-01T10:00:00Z",
                },
                {
                    "sync_uuid": "mobile-task-uuid-0001",
                    "disciplina_sync_uuid": d0["sync_uuid"],
                    "titulo": "Revisar Tensões de Cisalhamento no Ônibus",
                    "tipo": "Estudo",
                    "prazo": "2026-12-30",
                    "tempo_estimado_min": 45,
                    "concluida": 0,
                    "atualizado_em": "2099-01-01T11:00:00Z",
                },
            ],
            "resumos_antipdf": [
                {
                    "sync_uuid": res_salvo["sync_uuid"],
                    "disciplina_sync_uuid": d0["sync_uuid"],
                    "titulo": "Punção em Lajes NBR 6118",
                    "dominio_pct": 10,
                    "anotacoes_aluno": "Anotação feita offline no celular durante a aula.",
                    "atualizado_em": "2099-01-01T11:30:00Z",
                }
            ],
            "outbox_lousas": [
                {
                    "sync_uuid": "mobile-lousa-outbox-0001",
                    "nome_arquivo": "lousa_solos_celular.png",
                    "imagem_base64": b64_lousa,
                    "disciplina_sync_uuid": d0["sync_uuid"],
                    "disciplina_nome": d0["nome"],
                    "titulo": "Lousa Capturada Offline no Celular",
                    "anotacoes_aluno": "Foto tirada sem Wi-Fi na sala 302.",
                }
            ],
        }

        res_merge = mesclar_pacote_sincronizacao_v31(pacote_mobile)
        self.assertTrue(res_merge["ok"])
        self.assertEqual(res_merge["removidos_tombstone"], 1)
        self.assertEqual(res_merge["lousas_ocr_processadas"], 1)
        self.assertGreaterEqual(res_merge["criados"], 2)
        self.assertGreaterEqual(res_merge["atualizados"], 2)

        tarefas_pos = listar_tarefas()
        uuids_tar = {t["sync_uuid"]: t for t in tarefas_pos}
        self.assertNotIn(tar_apagar["sync_uuid"], uuids_tar)
        self.assertIn("mobile-task-uuid-0001", uuids_tar)
        self.assertEqual(uuids_tar[tar_local["sync_uuid"]]["titulo"], "Lista Delta-Merge Editada no Celular")
        self.assertEqual(int(uuids_tar[tar_local["sync_uuid"]]["concluida"]), 1)

        resumos_pos = {r["sync_uuid"]: r for r in listar_resumos_antipdf()}
        self.assertEqual(resumos_pos[res_salvo["sync_uuid"]]["anotacoes_aluno"], "Anotação feita offline no celular durante a aula.")
        self.assertEqual(int(resumos_pos[res_salvo["sync_uuid"]]["dominio_pct"]), 85)
        self.assertIn("mobile-lousa-outbox-0001", resumos_pos)
        self.assertEqual(resumos_pos["mobile-lousa-outbox-0001"]["tipo_fonte"], "lousa")

        # Re-importar o mesmo pacote é idempotente: não ressuscita tombstone nem duplica OCR da lousa
        res_merge_idem = mesclar_pacote_sincronizacao_v31(pacote_mobile)
        self.assertEqual(res_merge_idem["lousas_ocr_processadas"], 0)
        self.assertEqual(res_merge_idem["criados"], 0)
        self.assertNotIn(tar_apagar["sync_uuid"], {t["sync_uuid"] for t in listar_tarefas()})

        # Exclusão local também gera tombstone e retrocompatibilidade com pacote v3.0 funciona
        self.assertTrue(excluir_tarefa(int(uuids_tar["mobile-task-uuid-0001"]["id"])))
        bkp_v30 = exportar_backup_v3()
        res_v30 = mesclar_pacote_sincronizacao_v31(bkp_v30)
        self.assertTrue(res_v30["ok"])

    def test_10_manual_instalacao_pdf_disclaimer_crea_e_empacotador_multiplataforma(self) -> None:
        """IMP-020 (@SCN-037): auditoria pypdf de MANUAL_INSTALACAO.pdf (2 págs A4), disclaimer CONFEA/CREA nos PDFs e empacotar_windows.py."""
        import io
        import zipfile
        from pypdf import PdfReader  # type: ignore
        import empacotar_windows
        from rotinas.exportador_pdf import exportar_estudo_para_pdf, gerar_manual_instalacao_pdf

        raiz = Path(__file__).resolve().parent.parent

        # 1. MANUAL_INSTALACAO.pdf e portal/MANUAL_INSTALACAO.pdf idênticos, 2 páginas A4 legíveis via pypdf
        manual_raiz = raiz / "MANUAL_INSTALACAO.pdf"
        manual_portal = raiz / "portal" / "MANUAL_INSTALACAO.pdf"
        self.assertTrue(manual_raiz.is_file(), "MANUAL_INSTALACAO.pdf ausente na raiz")
        self.assertTrue(manual_portal.is_file(), "portal/MANUAL_INSTALACAO.pdf ausente")
        bytes_raiz = manual_raiz.read_bytes()
        self.assertEqual(bytes_raiz, manual_portal.read_bytes(), "MANUAL_INSTALACAO.pdf diverge de portal/MANUAL_INSTALACAO.pdf")

        # Geração programática em diretório temporário também produz 2 páginas A4 válidas
        with tempfile.TemporaryDirectory() as td_manual:
            arq_teste = Path(td_manual) / "manual_teste.pdf"
            pdf_mem = gerar_manual_instalacao_pdf(arq_teste)
            self.assertTrue(arq_teste.is_file())
            zip_win = empacotar_windows.gerar_pacote_limpo(Path(td_manual) / "win.zip", modo_macos_linux=False)
            zip_posix = empacotar_windows.gerar_pacote_limpo(Path(td_manual) / "posix.zip", modo_macos_linux=True)

            with zipfile.ZipFile(zip_win, "r") as zfw:
                nomes_w = set(zfw.namelist())
                for obrig_zip in (
                    "prancheta-civil/THIRD_PARTY_NOTICES.md",
                    "prancheta-civil/PRIVACY.md",
                    "prancheta-civil/MANUAL_INSTALACAO.pdf",
                    "prancheta-civil/portal/index.html",
                    "prancheta-civil/portal/MANUAL_INSTALACAO.pdf",
                    "prancheta-civil/iniciar_windows.bat",
                    "prancheta-civil/COMMIT.txt",
                ):
                    self.assertIn(obrig_zip, nomes_w)

            with zipfile.ZipFile(zip_posix, "r") as zfp:
                nomes_p = set(zfp.namelist())
                self.assertIn("prancheta-civil/iniciar_mac.command", nomes_p)
                self.assertIn("prancheta-civil/iniciar_linux.sh", nomes_p)
                self.assertNotIn("prancheta-civil/iniciar_windows.bat", nomes_p)
                modo_mac = (zfp.getinfo("prancheta-civil/iniciar_mac.command").external_attr >> 16) & 0o777
                modo_lin = (zfp.getinfo("prancheta-civil/iniciar_linux.sh").external_attr >> 16) & 0o777
                self.assertEqual(modo_mac, 0o755)
                self.assertEqual(modo_lin, 0o755)

        reader_manual = PdfReader(io.BytesIO(bytes_raiz))
        self.assertEqual(len(reader_manual.pages), 2)
        self.assertEqual(len(PdfReader(io.BytesIO(pdf_mem)).pages), 2)
        texto_manual = "\n".join(p.extract_text() or "" for p in reader_manual.pages)
        for termo_esperado in (
            "WINDOWS 10 / 11",
            "SmartScreen",
            "Gatekeeper",
            "iniciar_mac.command",
            "iniciar_linux.sh",
            "IndexedDB",
            ".prancheta-sync.json",
            "5.194/1966",
            "CONFEA/CREA",
            "ABNT",
            "PolyForm-Noncommercial-1.0.0",
        ):
            self.assertIn(termo_esperado, texto_manual, f"Termo ausente no MANUAL_INSTALACAO.pdf: {termo_esperado}")

        # 2. PDF de estudo exportado também estampa Disclaimer CONFEA/CREA (Lei 5.194/1966) e ABNT
        est_demo = processar_material_antipdf(
            texto="Dimensionamento preliminar de viga isostática de concreto armado sob flexão simples (ABNT NBR 6118).",
            disciplina_nome="Concreto Armado I",
            titulo="Viga Isostática NBR 6118",
        )
        res_demo = salvar_resumo_antipdf(
            disciplina_id=int(listar_disciplinas()[0]["id"]),
            titulo="Viga Isostática NBR 6118",
            origem_arquivo="viga.txt",
            texto_original="Flexão simples.",
            resultado_estudo=est_demo,
        )
        pdf_estudo = exportar_estudo_para_pdf(res_demo)
        texto_estudo_pdf = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_estudo)).pages)
        self.assertIn("CONFEA/CREA", texto_estudo_pdf)
        self.assertIn("5.194/1966", texto_estudo_pdf)
        self.assertIn("ABNT", texto_estudo_pdf)


if __name__ == "__main__":
    unittest.main()
