"""
SUB-ROTINA UTILITÁRIA: `gerar_pdf_exemplo.py`
=============================================
Gera um arquivo `.pdf` técnico real e válido (padrão PDF 1.4) na pasta `exemplos/`
sem exigir bibliotecas externas, para que o aluno possa testar imediatamente o
upload de PDF no Módulo Anti-PDF!
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_EXEMPLO_PATH = BASE_DIR / "exemplos" / "aula_mecanica_solos_tensoes.pdf"

LINHAS_AULA_SOLOS = [
    "APOSTILA TECNICA - MECANICA DOS SOLOS I e II (3o ANO ENGENHARIA CIVIL)",
    "Tema: Tensoes Efetivas de Terzaghi, Poropressao e Cisalhamento (Mohr-Coulomb)",
    " ",
    "1. O SOLO COMO SISTEMA TRIFASICO E TENSOES TOTAIS",
    "Diferente do aco ou do concreto, o solo e um meio particulado composto por graos",
    "minerais solidos, agua e ar nos vazios. A tensao vertical total (sigma) a uma",
    "profundidade z calcula-se pelo peso das camadas sobrejacentes: sigma = gama * z.",
    "Contudo, a tensao total isolada nao determina o recalque nem a ruptura do terreno.",
    " ",
    "2. PRINCIPIO DAS TENSOES EFETIVAS DE TERZAGHI",
    "Karl Terzaghi demonstrou o principio mais importante da Geotecnia: a deformacao",
    "e a resistencia dos solos dependem exclusivamente da tensao efetiva transmitida",
    "no contato grao a grao, definida pela equacao fundamental:",
    "sigma' = sigma - u",
    "Onde u = gama_w * h_w representa a poropressao (pressao neutra da agua nos poros).",
    "Como a agua nao resiste a esforcos cisalhantes, qualquer elevacao do lencol",
    "freatico ou infiltracao intensa de chuva aumenta a poropressao u e reduz a tensao",
    "efetiva sigma', provocando perda de resistencia e deslizamentos de taludes na obra.",
    " ",
    "3. RESISTENCIA AO CISALHAMENTO E CRITERIO DE MOHR-COULOMB",
    "No dimensionamento de fundacoes (NBR 6122), muros de arrimo e estabilidade de",
    "encostas (NBR 11682), a tensao cisalhante maxima suportada pelo solo e dada por:",
    "tau_r = c' + sigma' * tan(phi')",
    "Onde c' e a coesao efetiva entre particulas finas (tipica de argilas) e phi' e o",
    "angulo de atrito interno (predominante em areias e pedregulhos).",
    " ",
    "4. APLICACAO DIRETA EM CANTEIRO DE OBRAS",
    "Na pratica de obra, escavacoes de valas e subsolos abaixo do nivel d'agua exigem",
    "rebaixamento temporario do lencol freatico (ponteiras filtrantes) e drenagem",
    "eficiente atras de muros de arrimo (barbacas e manta geotextil). Sem drenagem,",
    "o empuxo hidrostatico soma-se ao empuxo de terra e reduz a tensao efetiva,",
    "levando muros de contencao e taludes ao colapso subito.",
]


def _escapar_pdf(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def garantir_pdf_exemplo() -> Path:
    """Cria `exemplos/aula_mecanica_solos_tensoes.pdf` caso ainda não exista."""
    if PDF_EXEMPLO_PATH.exists() and PDF_EXEMPLO_PATH.stat().st_size > 500:
        return PDF_EXEMPLO_PATH

    PDF_EXEMPLO_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Monta comandos gráficos de texto PDF (BT ... ET)
    comandos = ["BT", "/F1 11 Tf", "50 770 Td", "15 TL"]
    for idx, linha in enumerate(LINHAS_AULA_SOLOS):
        esc = _escapar_pdf(linha)
        if idx == 0:
            comandos.append(f"({esc}) Tj")
        else:
            comandos.append(f"T* ({esc}) Tj")
    comandos.append("ET")
    conteudo_stream = "\n".join(comandos).encode("latin-1")

    objetos = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(conteudo_stream)} >>\nstream\n".encode("latin-1")
            + conteudo_stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    buffer = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objetos:
        offsets.append(len(buffer))
        buffer.extend(obj)

    xref_pos = len(buffer)
    buffer.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    buffer.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buffer.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    buffer.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )

    PDF_EXEMPLO_PATH.write_bytes(bytes(buffer))
    return PDF_EXEMPLO_PATH


if __name__ == "__main__":
    caminho = garantir_pdf_exemplo()
    print(f"PDF de exemplo gerado com sucesso em: {caminho}")
