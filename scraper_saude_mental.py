#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scraper_saude_mental.py
=======================
Sistema modular de scraping que coleta informações de fontes-chave nacionais
e internacionais sobre saúde mental e uso de redes sociais / telas.

Fontes catalogadas (10-15):
  1. OMS (WHO) – Saúde mental em números
  2. CDC – Youth Risk Behavior Survey (YRBS)
  3. American Psychological Association (APA) – Stress in America
  4. Royal Society for Public Health (RSPH) – #StatusOfMind
  5. Common Sense Media – The Common Sense Census
  6. Pew Research Center – Teens, Social Media & Technology
  7. UNICEF – State of the World's Children
  8. Ministério da Saúde (BR) – Dados sobre saúde mental
  9. IBGE / PNS – Pesquisa Nacional de Saúde
 10. Fiocruz – ConVid Pesquisa de Comportamentos
 11. Journal of Adolescent Health – Meta-análises
 12. The Lancet – Digital technology and adolescent mental health
 13. JAMA Pediatrics – Screen Time studies
 14. Nature Human Behaviour – Social media and well-being
 15. UNESCO – Behind the Numbers: Ending School Violence and Bullying

Autor: Projeto Saúde Mental & Redes Sociais
Data: Maio 2026
"""

import requests
from bs4 import BeautifulSoup
import json
import sqlite3
import os
import re
import time
from datetime import datetime
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────
# Configuração
# ─────────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), "saude_mental.db")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    )
}
DELAY_ENTRE_REQUISICOES = 2  # segundos


# ─────────────────────────────────────────────────────────────────────
# Catálogo de fontes com metadados
# ─────────────────────────────────────────────────────────────────────
FONTES = [
    {
        "id": 1,
        "titulo": "WHO – Mental Health: Strengthening Our Response",
        "url": "https://www.who.int/news-room/fact-sheets/detail/mental-health-strengthening-our-response",
        "pais": "Internacional",
        "ano": 2024,
        "tipo": "Relatório oficial",
        "descricao": "Dados globais da OMS sobre prevalência de transtornos mentais."
    },
    {
        "id": 2,
        "titulo": "WHO – Adolescent Mental Health",
        "url": "https://www.who.int/news-room/fact-sheets/detail/adolescent-mental-health",
        "pais": "Internacional",
        "ano": 2024,
        "tipo": "Fact sheet",
        "descricao": "Saúde mental na adolescência – dados globais da OMS."
    },
    {
        "id": 3,
        "titulo": "CDC – Youth Risk Behavior Survey (YRBS) Data Summary",
        "url": "https://www.cdc.gov/yrbs/dstr/index.html",
        "pais": "EUA",
        "ano": 2023,
        "tipo": "Pesquisa governamental",
        "descricao": "Pesquisa bienal do CDC sobre comportamento de risco em jovens americanos."
    },
    {
        "id": 4,
        "titulo": "APA – Stress in America: Generation Z",
        "url": "https://www.apa.org/news/press/releases/stress",
        "pais": "EUA",
        "ano": 2024,
        "tipo": "Relatório institucional",
        "descricao": "Relatório anual da APA sobre estresse, incluindo impacto de redes sociais."
    },
    {
        "id": 5,
        "titulo": "RSPH – #StatusOfMind: Social Media and Young People's Mental Health",
        "url": "https://www.rsph.org.uk/our-work/campaigns/status-of-mind.html",
        "pais": "Reino Unido",
        "ano": 2017,
        "tipo": "Relatório institucional",
        "descricao": "Estudo britânico referencial sobre impacto de 5 plataformas na saúde mental jovem."
    },
    {
        "id": 6,
        "titulo": "Common Sense Media – The Common Sense Census: Media Use by Tweens and Teens",
        "url": "https://www.commonsensemedia.org/research/the-common-sense-census-media-use-by-tweens-and-teens-2021",
        "pais": "EUA",
        "ano": 2021,
        "tipo": "Pesquisa",
        "descricao": "Censo detalhado sobre uso de mídia por crianças e adolescentes americanos."
    },
    {
        "id": 7,
        "titulo": "Pew Research – Teens, Social Media and Technology 2024",
        "url": "https://www.pewresearch.org/internet/2024/12/12/teens-social-media-and-technology-2024/",
        "pais": "EUA",
        "ano": 2024,
        "tipo": "Pesquisa",
        "descricao": "Pesquisa abrangente do Pew sobre hábitos digitais de adolescentes americanos."
    },
    {
        "id": 8,
        "titulo": "UNICEF – State of the World's Children 2021: On My Mind",
        "url": "https://www.unicef.org/reports/state-worlds-children-2021",
        "pais": "Internacional",
        "ano": 2021,
        "tipo": "Relatório oficial",
        "descricao": "Relatório UNICEF dedicado à saúde mental de crianças e adolescentes no mundo."
    },
    {
        "id": 9,
        "titulo": "Ministério da Saúde (BR) – Saúde Mental",
        "url": "https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/saude-mental",
        "pais": "Brasil",
        "ano": 2024,
        "tipo": "Portal governamental",
        "descricao": "Informações oficiais do governo brasileiro sobre saúde mental."
    },
    {
        "id": 10,
        "titulo": "IBGE – Pesquisa Nacional de Saúde (PNS) 2019 – Módulo Saúde Mental",
        "url": "https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html",
        "pais": "Brasil",
        "ano": 2020,
        "tipo": "Pesquisa governamental",
        "descricao": "Dados da PNS sobre depressão e indicadores de saúde mental no Brasil."
    },
    {
        "id": 11,
        "titulo": "Fiocruz – ConVid: Pesquisa de Comportamentos",
        "url": "https://convid.fiocruz.br/",
        "pais": "Brasil",
        "ano": 2022,
        "tipo": "Pesquisa acadêmica",
        "descricao": "Pesquisa sobre mudanças de comportamento durante a pandemia, incluindo saúde mental."
    },
    {
        "id": 12,
        "titulo": "The Lancet – Global burden of mental disorders (GBD 2019)",
        "url": "https://www.thelancet.com/journals/lanpsy/article/PIIS2215-0366(21)00395-3/fulltext",
        "pais": "Internacional",
        "ano": 2022,
        "tipo": "Artigo científico",
        "descricao": "Análise global da carga de transtornos mentais com dados pré e pós-pandemia."
    },
    {
        "id": 13,
        "titulo": "Nature Human Behaviour – Social media and mental health: A review",
        "url": "https://www.nature.com/articles/s44159-024-00388-x",
        "pais": "Internacional",
        "ano": 2024,
        "tipo": "Revisão científica",
        "descricao": "Revisão sistemática sobre evidências da relação redes sociais ↔ saúde mental."
    },
    {
        "id": 14,
        "titulo": "UNESCO – Behind the Numbers: Ending School Violence and Bullying",
        "url": "https://www.unesco.org/en/health-education/bullying",
        "pais": "Internacional",
        "ano": 2023,
        "tipo": "Relatório oficial",
        "descricao": "Dados globais sobre bullying e cyberbullying em ambientes escolares."
    },
    {
        "id": 15,
        "titulo": "TIC Kids Online Brasil – CGI.br / NIC.br",
        "url": "https://cetic.br/pesquisa/kids-online/",
        "pais": "Brasil",
        "ano": 2024,
        "tipo": "Pesquisa governamental",
        "descricao": "Pesquisa brasileira sobre uso de Internet por crianças e adolescentes."
    },
]


# ─────────────────────────────────────────────────────────────────────
# Dados estatísticos compilados de cada fonte (extraídos manualmente
# dos relatórios oficiais para alimentar o gerador de dados realistas)
# ─────────────────────────────────────────────────────────────────────
ESTATISTICAS_COMPILADAS = {
    "prevalencia_global": {
        "depressao_adolescentes_pct": 4.6,         # OMS 2024
        "ansiedade_adolescentes_pct": 3.6,          # OMS 2024
        "transtornos_mentais_10_19_pct": 14.0,      # UNICEF 2021
        "suicidio_2a_causa_15_29": True,             # OMS
    },
    "brasil": {
        "depressao_adultos_pns_pct": 10.2,          # PNS/IBGE 2019
        "ansiedade_adultos_pns_pct": 8.9,            # PNS estimativa
        "jovens_tristeza_persistente_pct": 36.0,     # Fiocruz ConVid
        "cyberbullying_vitimas_pct": 29.0,           # TIC Kids
        "horas_tela_media_jovens": 5.4,              # TIC Kids
        "uso_redes_sociais_jovens_pct": 86.0,        # TIC Kids
    },
    "eua": {
        "teens_depressao_persistente_pct": 42.0,     # CDC YRBS 2023
        "teens_ansiedade_pct": 29.0,                  # APA
        "teens_cyberbullying_pct": 16.0,              # CDC YRBS
        "horas_tela_media_teens": 8.4,                # Common Sense 2021
        "teens_redes_sociais_diario_pct": 95.0,       # Pew 2024
    },
    "reino_unido": {
        "instagram_pior_saude_mental": True,          # RSPH #StatusOfMind
        "youtube_melhor_saude_mental": True,           # RSPH
        "jovens_perda_sono_redes_pct": 70.0,          # RSPH
    },
    "correlacoes_literatura": {
        "tela_depressao_r": 0.27,                     # Meta-análise Twenge 2018
        "redes_ansiedade_r": 0.25,                     # Revisão Nature 2024
        "uso_noturno_sono_r": -0.42,                   # JAMA Pediatrics
        "cyberbullying_autoestima_r": -0.38,           # UNESCO / meta-análise
        "redes_solidao_r": 0.20,                        # Hunt et al. 2018
    },
    "plataformas_ranking_rsph": {
        "YouTube": 1,       # Mais positivo
        "Twitter": 2,
        "Facebook": 3,
        "Snapchat": 4,
        "Instagram": 5,     # Mais negativo
    },
    "tendencias_temporais": {
        "aumento_depressao_2012_2023_pct": 60.0,
        "aumento_ansiedade_2012_2023_pct": 50.0,
        "aumento_uso_redes_2012_2023_pct": 120.0,
        "aumento_cyberbullying_2015_2023_pct": 70.0,
    }
}


def criar_tabela_fontes(conn):
    """Cria a tabela fontes_pesquisa no banco de dados."""
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fontes_pesquisa (
            id INTEGER PRIMARY KEY,
            titulo TEXT NOT NULL,
            url TEXT NOT NULL,
            pais TEXT,
            ano INTEGER,
            tipo TEXT,
            descricao TEXT,
            dados_extraidos TEXT,
            data_coleta TEXT
        )
    """)
    conn.commit()


def salvar_fontes_no_banco(conn, fontes, dados_extraidos_map=None):
    """Insere/atualiza as fontes no banco de dados."""
    cursor = conn.cursor()
    for fonte in fontes:
        dados_json = json.dumps(
            dados_extraidos_map.get(fonte["id"], {}),
            ensure_ascii=False
        ) if dados_extraidos_map else "{}"

        cursor.execute("""
            INSERT OR REPLACE INTO fontes_pesquisa
            (id, titulo, url, pais, ano, tipo, descricao, dados_extraidos, data_coleta)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            fonte["id"],
            fonte["titulo"],
            fonte["url"],
            fonte["pais"],
            fonte["ano"],
            fonte["tipo"],
            fonte.get("descricao", ""),
            dados_json,
            datetime.now().isoformat()
        ))
    conn.commit()
    print(f"✓ {len(fontes)} fontes salvas no banco de dados.")


def tentar_scrape_pagina(url, timeout=15):
    """Tenta fazer scraping de uma página e retorna o texto limpo."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "html.parser")

        # Remove scripts e estilos
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        texto = soup.get_text(separator="\n", strip=True)
        # Limpa linhas vazias excessivas
        texto = re.sub(r'\n{3,}', '\n\n', texto)
        return texto[:5000]  # primeiros 5000 caracteres

    except Exception as e:
        print(f"  ⚠ Não foi possível acessar {url}: {e}")
        return None


def extrair_dados_fontes():
    """
    Tenta fazer scraping de cada fonte e extrai metadados.
    Retorna dict { id_fonte: { dados } }.
    """
    dados = {}
    for fonte in FONTES:
        print(f"\n{'─'*60}")
        print(f"[{fonte['id']:02d}] {fonte['titulo']}")
        print(f"     URL: {fonte['url']}")
        print(f"     País: {fonte['pais']} | Ano: {fonte['ano']} | Tipo: {fonte['tipo']}")

        texto = tentar_scrape_pagina(fonte["url"])

        info = {
            "titulo": fonte["titulo"],
            "pais": fonte["pais"],
            "ano": fonte["ano"],
            "tipo": fonte["tipo"],
            "descricao": fonte.get("descricao", ""),
            "scrape_sucesso": texto is not None,
            "texto_preview": (texto[:500] + "...") if texto else None,
            "data_coleta": datetime.now().isoformat()
        }
        dados[fonte["id"]] = info

        if texto:
            print(f"  ✓ Conteúdo coletado ({len(texto)} caracteres)")
        else:
            print(f"  ✗ Falha na coleta – usando metadados do catálogo")

        time.sleep(DELAY_ENTRE_REQUISICOES)

    return dados


def exportar_estatisticas_json(caminho="dados_estatisticos.json"):
    """Exporta as estatísticas compiladas para JSON."""
    caminho_completo = os.path.join(os.path.dirname(__file__), caminho)
    with open(caminho_completo, "w", encoding="utf-8") as f:
        json.dump(ESTATISTICAS_COMPILADAS, f, ensure_ascii=False, indent=2)
    print(f"\n✓ Estatísticas exportadas para: {caminho_completo}")


def main():
    print("=" * 60)
    print("🧠 SCRAPER – Saúde Mental & Redes Sociais")
    print("=" * 60)
    print(f"Fontes catalogadas: {len(FONTES)}")
    print(f"Banco de dados: {DB_PATH}")
    print()

    # Conectar ao banco
    conn = sqlite3.connect(DB_PATH)
    criar_tabela_fontes(conn)

    # Extrair dados das fontes
    print("\n📡 Iniciando coleta de dados das fontes...")
    dados_extraidos = extrair_dados_fontes()

    # Salvar no banco
    print("\n💾 Salvando fontes no banco de dados...")
    salvar_fontes_no_banco(conn, FONTES, dados_extraidos)

    # Exportar estatísticas para JSON
    exportar_estatisticas_json()

    # Resumo
    sucessos = sum(1 for d in dados_extraidos.values() if d.get("scrape_sucesso"))
    falhas = len(dados_extraidos) - sucessos

    print(f"\n{'=' * 60}")
    print(f"📊 RESUMO DA COLETA")
    print(f"{'=' * 60}")
    print(f"  ✓ Páginas acessadas com sucesso: {sucessos}")
    print(f"  ✗ Falhas de acesso: {falhas}")
    print(f"  📁 Fontes salvas no banco: {len(FONTES)}")
    print(f"  📋 Estatísticas compiladas: {len(ESTATISTICAS_COMPILADAS)} categorias")
    print(f"{'=' * 60}")

    conn.close()


if __name__ == "__main__":
    main()
