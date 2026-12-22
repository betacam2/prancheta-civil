"""
CATÁLOGO OFFLINE DE IES DE ENGENHARIA CIVIL DO BRASIL (MEC/INEP): `ies_brasil.py`
=================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).

Baseado em Dados Abertos públicos do MEC/INEP (Censo da Educação Superior / e-MEC),
cobrindo instituições públicas e privadas que ofertam Engenharia Civil nas 27 UFs
do Brasil, com suporte a mesclagem local opcional de `ies_brasil_cache.json` em
`PRANCHETA_DADOS_DIR` (zero chamada de rede no runtime do aplicativo).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent.parent

UFS_BRASIL: Tuple[str, ...] = (
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
)

CATEGORIAS_IES_VALIDAS: Tuple[str, ...] = (
    "Pública Federal",
    "Pública Estadual",
    "Pública Municipal",
    "Privada",
)

# Catálogo base offline cobrindo as 27 UFs (públicas e privadas de Engenharia Civil)
CATALOGO_IES_ENG_CIVIL_BRASIL: List[Dict[str, Any]] = [
    # --- AC ---
    {"sigla": "UFAC", "nome": "Universidade Federal do Acre", "uf": "AC", "categoria": "Pública Federal", "unidades": ["Rio Branco"]},
    {"sigla": "UNINORTE", "nome": "Centro Universitário Uninorte", "uf": "AC", "categoria": "Privada", "unidades": ["Rio Branco"]},
    # --- AL ---
    {"sigla": "UFAL", "nome": "Universidade Federal de Alagoas", "uf": "AL", "categoria": "Pública Federal", "unidades": ["Maceió", "Delmiro Gouveia"]},
    {"sigla": "CESMAC", "nome": "Centro Universitário Cesmac", "uf": "AL", "categoria": "Privada", "unidades": ["Maceió"]},
    # --- AM ---
    {"sigla": "UFAM", "nome": "Universidade Federal do Amazonas", "uf": "AM", "categoria": "Pública Federal", "unidades": ["Manaus"]},
    {"sigla": "UEA", "nome": "Universidade do Estado do Amazonas", "uf": "AM", "categoria": "Pública Estadual", "unidades": ["Manaus"]},
    {"sigla": "FAMETRO", "nome": "Centro Universitário Fametro", "uf": "AM", "categoria": "Privada", "unidades": ["Manaus"]},
    # --- AP ---
    {"sigla": "UNIFAP", "nome": "Universidade Federal do Amapá", "uf": "AP", "categoria": "Pública Federal", "unidades": ["Macapá"]},
    {"sigla": "CEAP", "nome": "Centro de Ensino Superior do Amapá", "uf": "AP", "categoria": "Privada", "unidades": ["Macapá"]},
    # --- BA ---
    {"sigla": "UFBA", "nome": "Universidade Federal da Bahia", "uf": "BA", "categoria": "Pública Federal", "unidades": ["Salvador (Escola Politécnica)"]},
    {"sigla": "UEFS", "nome": "Universidade Estadual de Feira de Santana", "uf": "BA", "categoria": "Pública Estadual", "unidades": ["Feira de Santana"]},
    {"sigla": "UFRB", "nome": "Universidade Federal do Recôncavo da Bahia", "uf": "BA", "categoria": "Pública Federal", "unidades": ["Cruz das Almas"]},
    {"sigla": "UFOB", "nome": "Universidade Federal do Oeste da Bahia", "uf": "BA", "categoria": "Pública Federal", "unidades": ["Barreiras"]},
    {"sigla": "SENAI CIMATEC", "nome": "Centro Universitário SENAI CIMATEC", "uf": "BA", "categoria": "Privada", "unidades": ["Salvador"]},
    {"sigla": "UNIFACS", "nome": "Universidade Salvador", "uf": "BA", "categoria": "Privada", "unidades": ["Salvador", "Feira de Santana"]},
    # --- CE ---
    {"sigla": "UFC", "nome": "Universidade Federal do Ceará", "uf": "CE", "categoria": "Pública Federal", "unidades": ["Fortaleza (Pici)", "Crateús", "Russas"]},
    {"sigla": "IFCE", "nome": "Instituto Federal do Ceará", "uf": "CE", "categoria": "Pública Federal", "unidades": ["Fortaleza", "Juazeiro do Norte", "Quixeramobim"]},
    {"sigla": "UNIFOR", "nome": "Universidade de Fortaleza", "uf": "CE", "categoria": "Privada", "unidades": ["Fortaleza"]},
    # --- DF ---
    {"sigla": "UnB", "nome": "Universidade de Brasília", "uf": "DF", "categoria": "Pública Federal", "unidades": ["Brasília (Darcy Ribeiro)"]},
    {"sigla": "UniCEUB", "nome": "Centro Universitário de Brasília", "uf": "DF", "categoria": "Privada", "unidades": ["Brasília (Asa Norte)", "Taguatinga"]},
    {"sigla": "UCB", "nome": "Universidade Católica de Brasília", "uf": "DF", "categoria": "Privada", "unidades": ["Taguatinga"]},
    # --- ES ---
    {"sigla": "UFES", "nome": "Universidade Federal do Espírito Santo", "uf": "ES", "categoria": "Pública Federal", "unidades": ["Vitória (Goiabeiras)"]},
    {"sigla": "IFES", "nome": "Instituto Federal do Espírito Santo", "uf": "ES", "categoria": "Pública Federal", "unidades": ["Vitória", "Colatina"]},
    {"sigla": "UVV", "nome": "Universidade Vila Velha", "uf": "ES", "categoria": "Privada", "unidades": ["Vila Velha"]},
    # --- GO ---
    {"sigla": "UFG", "nome": "Universidade Federal de Goiás", "uf": "GO", "categoria": "Pública Federal", "unidades": ["Goiânia (Praça Universitária)", "Aparecida de Goiânia"]},
    {"sigla": "UEG", "nome": "Universidade Estadual de Goiás", "uf": "GO", "categoria": "Pública Estadual", "unidades": ["Anápolis"]},
    {"sigla": "PUC Goiás", "nome": "Pontifícia Universidade Católica de Goiás", "uf": "GO", "categoria": "Privada", "unidades": ["Goiânia"]},
    # --- MA ---
    {"sigla": "UFMA", "nome": "Universidade Federal do Maranhão", "uf": "MA", "categoria": "Pública Federal", "unidades": ["São Luís", "Balsas"]},
    {"sigla": "UEMA", "nome": "Universidade Estadual do Maranhão", "uf": "MA", "categoria": "Pública Estadual", "unidades": ["São Luís"]},
    {"sigla": "CEUMA", "nome": "Universidade Ceuma", "uf": "MA", "categoria": "Privada", "unidades": ["São Luís", "Imperatriz"]},
    # --- MG ---
    {"sigla": "UFMG", "nome": "Universidade Federal de Minas Gerais", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Belo Horizonte (Pampulha)"]},
    {"sigla": "UFJF", "nome": "Universidade Federal de Juiz de Fora", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Juiz de Fora"]},
    {"sigla": "UFU", "nome": "Universidade Federal de Uberlândia", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Uberlândia (Santa Mônica)"]},
    {"sigla": "UFOP", "nome": "Universidade Federal de Ouro Preto", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Ouro Preto (Escola de Minas)"]},
    {"sigla": "UFV", "nome": "Universidade Federal de Viçosa", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Viçosa", "Rio Paranaíba"]},
    {"sigla": "UNIFEI", "nome": "Universidade Federal de Itajubá", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Itajubá", "Itabira"]},
    {"sigla": "CEFET-MG", "nome": "Centro Federal de Educação Tecnológica de Minas Gerais", "uf": "MG", "categoria": "Pública Federal", "unidades": ["Belo Horizonte", "Curvelo", "Varginha"]},
    {"sigla": "PUC Minas", "nome": "Pontifícia Universidade Católica de Minas Gerais", "uf": "MG", "categoria": "Privada", "unidades": ["Belo Horizonte (Coração Eucarístico)", "Barreiro", "Poços de Caldas"]},
    # --- MS ---
    {"sigla": "UFMS", "nome": "Universidade Federal de Mato Grosso do Sul", "uf": "MS", "categoria": "Pública Federal", "unidades": ["Campo Grande"]},
    {"sigla": "UCDB", "nome": "Universidade Católica Dom Bosco", "uf": "MS", "categoria": "Privada", "unidades": ["Campo Grande"]},
    # --- MT ---
    {"sigla": "UFMT", "nome": "Universidade Federal de Mato Grosso", "uf": "MT", "categoria": "Pública Federal", "unidades": ["Cuiabá", "Várzea Grande"]},
    {"sigla": "UNEMAT", "nome": "Universidade do Estado de Mato Grosso", "uf": "MT", "categoria": "Pública Estadual", "unidades": ["Sinop", "Tangará da Serra", "Barra do Bugres"]},
    {"sigla": "UNIC", "nome": "Universidade de Cuiabá", "uf": "MT", "categoria": "Privada", "unidades": ["Cuiabá"]},
    # --- PA ---
    {"sigla": "UFPA", "nome": "Universidade Federal do Pará", "uf": "PA", "categoria": "Pública Federal", "unidades": ["Belém (Guamá)", "Tucuruí"]},
    {"sigla": "UNIFESSPA", "nome": "Universidade Federal do Sul e Sudeste do Pará", "uf": "PA", "categoria": "Pública Federal", "unidades": ["Marabá"]},
    {"sigla": "UNAMA", "nome": "Universidade da Amazônia", "uf": "PA", "categoria": "Privada", "unidades": ["Belém", "Ananindeua"]},
    # --- PB ---
    {"sigla": "UFPB", "nome": "Universidade Federal da Paraíba", "uf": "PB", "categoria": "Pública Federal", "unidades": ["João Pessoa"]},
    {"sigla": "UFCG", "nome": "Universidade Federal de Campina Grande", "uf": "PB", "categoria": "Pública Federal", "unidades": ["Campina Grande", "Pombal"]},
    {"sigla": "UNIPÊ", "nome": "Centro Universitário de João Pessoa", "uf": "PB", "categoria": "Privada", "unidades": ["João Pessoa"]},
    # --- PE ---
    {"sigla": "UFPE", "nome": "Universidade Federal de Pernambuco", "uf": "PE", "categoria": "Pública Federal", "unidades": ["Recife", "Caruaru"]},
    {"sigla": "UPE", "nome": "Universidade de Pernambuco", "uf": "PE", "categoria": "Pública Estadual", "unidades": ["Recife (Poli-UPE)"]},
    {"sigla": "UNICAP", "nome": "Universidade Católica de Pernambuco", "uf": "PE", "categoria": "Privada", "unidades": ["Recife"]},
    # --- PI ---
    {"sigla": "UFPI", "nome": "Universidade Federal do Piauí", "uf": "PI", "categoria": "Pública Federal", "unidades": ["Teresina"]},
    {"sigla": "UESPI", "nome": "Universidade Estadual do Piauí", "uf": "PI", "categoria": "Pública Estadual", "unidades": ["Teresina"]},
    {"sigla": "UNINOVAFAPI", "nome": "Centro Universitário Uninovafapi", "uf": "PI", "categoria": "Privada", "unidades": ["Teresina"]},
    # --- PR ---
    {"sigla": "UFPR", "nome": "Universidade Federal do Paraná", "uf": "PR", "categoria": "Pública Federal", "unidades": ["Curitiba (Centro Politécnico)", "Pontal do Paraná"]},
    {"sigla": "UTFPR", "nome": "Universidade Tecnológica Federal do Paraná", "uf": "PR", "categoria": "Pública Federal", "unidades": ["Curitiba", "Apucarana", "Campo Mourão", "Guarapuava", "Pato Branco", "Toledo"]},
    {"sigla": "UEL", "nome": "Universidade Estadual de Londrina", "uf": "PR", "categoria": "Pública Estadual", "unidades": ["Londrina"]},
    {"sigla": "UEM", "nome": "Universidade Estadual de Maringá", "uf": "PR", "categoria": "Pública Estadual", "unidades": ["Maringá"]},
    {"sigla": "PUCPR", "nome": "Pontifícia Universidade Católica do Paraná", "uf": "PR", "categoria": "Privada", "unidades": ["Curitiba", "Londrina"]},
    {"sigla": "UP", "nome": "Universidade Positivo", "uf": "PR", "categoria": "Privada", "unidades": ["Curitiba"]},
    # --- RJ ---
    {"sigla": "UFRJ", "nome": "Universidade Federal do Rio de Janeiro", "uf": "RJ", "categoria": "Pública Federal", "unidades": ["Rio de Janeiro (Cidade Universitária / Poli)", "Macaé"]},
    {"sigla": "UFF", "nome": "Universidade Federal Fluminense", "uf": "RJ", "categoria": "Pública Federal", "unidades": ["Niterói (Praia Vermelha)"]},
    {"sigla": "UERJ", "nome": "Universidade do Estado do Rio de Janeiro", "uf": "RJ", "categoria": "Pública Estadual", "unidades": ["Rio de Janeiro (Maracanã)"]},
    {"sigla": "IME", "nome": "Instituto Militar de Engenharia", "uf": "RJ", "categoria": "Pública Federal", "unidades": ["Rio de Janeiro (Praia Vermelha)"]},
    {"sigla": "CEFET/RJ", "nome": "Centro Federal de Educação Tecnológica Celso Suckow da Fonseca", "uf": "RJ", "categoria": "Pública Federal", "unidades": ["Rio de Janeiro (Maracanã)", "Nova Iguaçu"]},
    {"sigla": "PUC-Rio", "nome": "Pontifícia Universidade Católica do Rio de Janeiro", "uf": "RJ", "categoria": "Privada", "unidades": ["Rio de Janeiro (Gávea)"]},
    {"sigla": "UVA", "nome": "Universidade Veiga de Almeida", "uf": "RJ", "categoria": "Privada", "unidades": ["Rio de Janeiro (Tijuca)", "Barra da Tijuca", "Cabo Frio"]},
    # --- RN ---
    {"sigla": "UFRN", "nome": "Universidade Federal do Rio Grande do Norte", "uf": "RN", "categoria": "Pública Federal", "unidades": ["Natal"]},
    {"sigla": "UFERSA", "nome": "Universidade Federal Rural do Semi-Árido", "uf": "RN", "categoria": "Pública Federal", "unidades": ["Mossoró", "Angicos", "Caraúbas", "Pau dos Ferros"]},
    {"sigla": "UNP", "nome": "Universidade Potiguar", "uf": "RN", "categoria": "Privada", "unidades": ["Natal", "Mossoró"]},
    # --- RO ---
    {"sigla": "UNIR", "nome": "Universidade Federal de Rondônia", "uf": "RO", "categoria": "Pública Federal", "unidades": ["Porto Velho"]},
    {"sigla": "UNISL", "nome": "Centro Universitário São Lucas", "uf": "RO", "categoria": "Privada", "unidades": ["Porto Velho"]},
    # --- RR ---
    {"sigla": "UFRR", "nome": "Universidade Federal de Roraima", "uf": "RR", "categoria": "Pública Federal", "unidades": ["Boa Vista"]},
    {"sigla": "ESTÁCIO RR", "nome": "Centro Universitário Estácio da Amazônia", "uf": "RR", "categoria": "Privada", "unidades": ["Boa Vista"]},
    # --- RS ---
    {"sigla": "UFRGS", "nome": "Universidade Federal do Rio Grande do Sul", "uf": "RS", "categoria": "Pública Federal", "unidades": ["Porto Alegre"]},
    {"sigla": "UFSM", "nome": "Universidade Federal de Santa Maria", "uf": "RS", "categoria": "Pública Federal", "unidades": ["Santa Maria"]},
    {"sigla": "FURG", "nome": "Universidade Federal do Rio Grande", "uf": "RS", "categoria": "Pública Federal", "unidades": ["Rio Grande"]},
    {"sigla": "PUCRS", "nome": "Pontifícia Universidade Católica do Rio Grande do Sul", "uf": "RS", "categoria": "Privada", "unidades": ["Porto Alegre"]},
    {"sigla": "UNISINOS", "nome": "Universidade do Vale do Rio dos Sinos", "uf": "RS", "categoria": "Privada", "unidades": ["São Leopoldo"]},
    {"sigla": "UPF", "nome": "Universidade de Passo Fundo", "uf": "RS", "categoria": "Privada", "unidades": ["Passo Fundo"]},
    # --- SC ---
    {"sigla": "UFSC", "nome": "Universidade Federal de Santa Catarina", "uf": "SC", "categoria": "Pública Federal", "unidades": ["Florianópolis (Trindade)", "Joinville"]},
    {"sigla": "UDESC", "nome": "Universidade do Estado de Santa Catarina", "uf": "SC", "categoria": "Pública Estadual", "unidades": ["Joinville", "Ibirama"]},
    {"sigla": "FURB", "nome": "Universidade Regional de Blumenau", "uf": "SC", "categoria": "Pública Municipal", "unidades": ["Blumenau"]},
    {"sigla": "UNESC", "nome": "Universidade do Extremo Sul Catarinense", "uf": "SC", "categoria": "Privada", "unidades": ["Criciúma"]},
    # --- SE ---
    {"sigla": "UFS", "nome": "Universidade Federal de Sergipe", "uf": "SE", "categoria": "Pública Federal", "unidades": ["São Cristóvão"]},
    {"sigla": "UNIT", "nome": "Universidade Tiradentes", "uf": "SE", "categoria": "Privada", "unidades": ["Aracaju"]},
    # --- SP ---
    {"sigla": "USP", "nome": "Universidade de São Paulo", "uf": "SP", "categoria": "Pública Estadual", "unidades": ["São Paulo (Escola Politécnica)", "São Carlos (EESC)"]},
    {"sigla": "UNICAMP", "nome": "Universidade Estadual de Campinas", "uf": "SP", "categoria": "Pública Estadual", "unidades": ["Campinas (FECFAU)"]},
    {"sigla": "UNESP", "nome": "Universidade Estadual Paulista Júlio de Mesquita Filho", "uf": "SP", "categoria": "Pública Estadual", "unidades": ["Ilha Solteira", "Bauru", "Guaratinguetá"]},
    {"sigla": "UFSCar", "nome": "Universidade Federal de São Carlos", "uf": "SP", "categoria": "Pública Federal", "unidades": ["São Carlos"]},
    {"sigla": "UNIFESP", "nome": "Universidade Federal de São Paulo", "uf": "SP", "categoria": "Pública Federal", "unidades": ["São José dos Campos"]},
    {"sigla": "IFSP", "nome": "Instituto Federal de São Paulo", "uf": "SP", "categoria": "Pública Federal", "unidades": ["São Paulo", "Caraguatatuba", "Votuporanga"]},
    {"sigla": "MACKENZIE", "nome": "Universidade Presbiteriana Mackenzie", "uf": "SP", "categoria": "Privada", "unidades": ["São Paulo (Higienópolis)", "Campinas"]},
    {"sigla": "IMT (Mauá)", "nome": "Instituto Mauá de Tecnologia", "uf": "SP", "categoria": "Privada", "unidades": ["São Caetano do Sul"]},
    {"sigla": "FEI", "nome": "Centro Universitário FEI", "uf": "SP", "categoria": "Privada", "unidades": ["São Bernardo do Campo"]},
    {"sigla": "PUC-Campinas", "nome": "Pontifícia Universidade Católica de Campinas", "uf": "SP", "categoria": "Privada", "unidades": ["Campinas"]},
    {"sigla": "USJT", "nome": "Universidade São Judas Tadeu", "uf": "SP", "categoria": "Privada", "unidades": ["São Paulo (Mooca)", "Paulista", "Butantã"]},
    {"sigla": "UAM", "nome": "Universidade Anhembi Morumbi", "uf": "SP", "categoria": "Privada", "unidades": ["São Paulo (Vila Olímpia)", "Mooca"]},
    {"sigla": "UNIP", "nome": "Universidade Paulista", "uf": "SP", "categoria": "Privada", "unidades": ["São Paulo", "Campinas", "Ribeirão Preto", "Santos", "São José dos Campos"]},
    # --- TO ---
    {"sigla": "UFT", "nome": "Universidade Federal do Tocantins", "uf": "TO", "categoria": "Pública Federal", "unidades": ["Palmas"]},
    {"sigla": "CEULP/ULBRA", "nome": "Centro Universitário Luterano de Palmas", "uf": "TO", "categoria": "Privada", "unidades": ["Palmas"]},
]


def obter_caminho_cache_ies() -> Path:
    """Retorna o caminho do cache semestral `ies_brasil_cache.json` dentro de `PRANCHETA_DADOS_DIR`."""
    custom = os.environ.get("PRANCHETA_DADOS_DIR", "").strip()
    base_dados = Path(custom).resolve() if custom else (BASE_DIR / "dados").resolve()
    return base_dados / "ies_brasil_cache.json"


def validar_registro_ies(item: Any) -> Optional[Dict[str, Any]]:
    """Valida e normaliza um registro de IES de Engenharia Civil; retorna `None` se inválido."""
    if not isinstance(item, dict):
        return None
    sigla = str(item.get("sigla") or "").strip()[:30]
    nome = str(item.get("nome") or "").strip()[:160]
    uf = str(item.get("uf") or "").strip().upper()
    categoria = str(item.get("categoria") or "Privada").strip()[:40]
    unidades_raw = item.get("unidades")

    if not sigla or len(nome) < 3 or uf not in UFS_BRASIL:
        return None
    if categoria not in CATEGORIAS_IES_VALIDAS:
        cat_low = categoria.lower()
        if "federal" in cat_low:
            categoria = "Pública Federal"
        elif "estadual" in cat_low:
            categoria = "Pública Estadual"
        elif "municipal" in cat_low:
            categoria = "Pública Municipal"
        else:
            categoria = "Privada"

    if not isinstance(unidades_raw, list):
        return None
    unidades: List[str] = []
    vistas = set()
    for u in unidades_raw:
        u_limpa = str(u or "").strip()[:100]
        chave_u = u_limpa.lower()
        if u_limpa and chave_u not in vistas:
            vistas.add(chave_u)
            unidades.append(u_limpa)
    if not unidades:
        return None

    return {
        "sigla": sigla,
        "nome": nome,
        "uf": uf,
        "categoria": categoria,
        "unidades": unidades,
        "rotulo": f"{sigla} — {nome} ({uf})",
    }


def carregar_catalogo_ies_ativo() -> List[Dict[str, Any]]:
    """
    Devolve o catálogo offline de IES de Engenharia Civil nas 27 UFs mesclado
    opcionalmente com `PRANCHETA_DADOS_DIR/ies_brasil_cache.json` (se existir e for válido).
    NUNCA realiza chamadas de rede.
    """
    mapa: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for base_item in CATALOGO_IES_ENG_CIVIL_BRASIL:
        validado = validar_registro_ies(base_item)
        if validado:
            chave = (validado["uf"], validado["sigla"].upper())
            mapa[chave] = validado

    caminho_cache = obter_caminho_cache_ies()
    try:
        if caminho_cache.is_file() and caminho_cache.stat().st_size <= 5 * 1024 * 1024:
            bruto = json.loads(caminho_cache.read_text(encoding="utf-8"))
            lista_extra = bruto.get("ies") if isinstance(bruto, dict) else bruto
            if isinstance(lista_extra, list):
                for item_extra in lista_extra:
                    val_extra = validar_registro_ies(item_extra)
                    if not val_extra:
                        continue
                    chave = (val_extra["uf"], val_extra["sigla"].upper())
                    if chave in mapa:
                        existente = mapa[chave]
                        unids_exist = list(existente["unidades"])
                        vistas = {u.lower() for u in unids_exist}
                        for u_nova in val_extra["unidades"]:
                            if u_nova.lower() not in vistas:
                                vistas.add(u_nova.lower())
                                unids_exist.append(u_nova)
                        existente["unidades"] = unids_exist
                    else:
                        mapa[chave] = val_extra
    except Exception:
        # Fallback seguro: cache corrompido ou ilegível jamais interrompe o boot offline
        pass

    return sorted(mapa.values(), key=lambda x: (x["uf"], x["sigla"].upper(), x["nome"]))
