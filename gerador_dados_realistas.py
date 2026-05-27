#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerador_dados_realistas.py
==========================
Gera dados de demonstração baseados em estatísticas reais de estudos publicados
sobre saúde mental e uso de redes sociais / tempo de tela.

O banco final (saude_mental.db) terá ~500 MB com as seguintes tabelas:
  - respondentes          (~2.000.000 registros)
  - comportamento_digital (~2.000.000 registros)
  - saude_mental           (~2.000.000 registros)
  - posts_publicos         (~500.000 registros)
  - fontes_pesquisa        (15 registros – populada pelo scraper)

Os dados seguem distribuições calibradas com base em:
  - CDC YRBS 2023
  - PNS/IBGE 2019
  - Pew Research 2024
  - Common Sense Media 2021
  - RSPH #StatusOfMind
  - UNICEF State of the World's Children 2021
  - TIC Kids Online Brasil 2024

Autor: Projeto Saúde Mental & Redes Sociais
"""

import sqlite3
import os
import sys
import numpy as np
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────
# Configuração
# ─────────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saude_mental.db")

# Para atingir ~500MB: ~2M respondentes + 500K posts
N_RESPONDENTES = 2_000_000
N_POSTS = 500_000
BATCH_SIZE = 50_000

np.random.seed(42)
random.seed(42)

# ─────────────────────────────────────────────────────────────────────
# Distribuições baseadas em estatísticas reais
# ─────────────────────────────────────────────────────────────────────

FAIXAS_ETARIAS = ["10-14", "15-19", "20-24", "25-34", "35-44", "45-54", "55-64", "65+"]
FAIXAS_PESOS = [0.10, 0.18, 0.20, 0.18, 0.13, 0.10, 0.07, 0.04]

SEXOS = ["Masculino", "Feminino", "Outro"]
SEXOS_PESOS = [0.48, 0.50, 0.02]

PAISES = [
    "Brasil", "Brasil", "Brasil", "Brasil",  # 40% Brasil
    "EUA", "EUA",                              # 20% EUA
    "Reino Unido",                             # 10%
    "Índia",                                    # 7%
    "México",                                   # 5%
    "Alemanha",                                 # 4%
    "Japão",                                    # 4%
    "Argentina",                                # 3%
    "Canadá",                                   # 3%
    "Austrália",                                # 2%
    "Nigéria",                                  # 2%
]

ESTADOS_BR = [
    "SP", "RJ", "MG", "BA", "RS", "PR", "PE", "CE", "PA", "MA",
    "GO", "SC", "PB", "AM", "ES", "RN", "AL", "PI", "MT", "DF",
    "MS", "SE", "RO", "TO", "AC", "AP", "RR"
]
ESTADOS_BR_PESOS = [
    0.22, 0.08, 0.10, 0.07, 0.06, 0.06, 0.05, 0.04, 0.04, 0.03,
    0.03, 0.03, 0.02, 0.02, 0.02, 0.02, 0.02, 0.01, 0.01, 0.02,
    0.01, 0.01, 0.01, 0.01, 0.005, 0.005, 0.003
]
# Normalizar
_s = sum(ESTADOS_BR_PESOS)
ESTADOS_BR_PESOS = [p / _s for p in ESTADOS_BR_PESOS]

PLATAFORMAS = ["Instagram", "TikTok", "YouTube", "Twitter/X", "Facebook",
               "Snapchat", "WhatsApp", "Reddit", "Discord", "Telegram"]
PLATAFORMAS_PESOS = [0.22, 0.20, 0.18, 0.10, 0.08, 0.06, 0.06, 0.04, 0.03, 0.03]

ANOS = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
ANOS_PESOS = [0.05, 0.08, 0.12, 0.14, 0.16, 0.18, 0.16, 0.11]

# Parâmetros por faixa etária para gerar correlações realistas
# { faixa: (horas_tela_media, horas_tela_std, base_ansiedade, base_depressao, ...) }
PARAMS_FAIXA = {
    "10-14": {"tela_mu": 4.5, "tela_std": 2.0, "redes_mu": 2.5, "redes_std": 1.5,
              "ans_base": 25, "dep_base": 18, "sol_base": 22, "sono_base": 65,
              "auto_base": 62, "cyber_pct": 0.22},
    "15-19": {"tela_mu": 7.5, "tela_std": 2.5, "redes_mu": 4.5, "redes_std": 2.0,
              "ans_base": 35, "dep_base": 30, "sol_base": 30, "sono_base": 55,
              "auto_base": 52, "cyber_pct": 0.29},
    "20-24": {"tela_mu": 8.0, "tela_std": 2.8, "redes_mu": 4.0, "redes_std": 2.0,
              "ans_base": 32, "dep_base": 28, "sol_base": 28, "sono_base": 58,
              "auto_base": 55, "cyber_pct": 0.18},
    "25-34": {"tela_mu": 6.5, "tela_std": 2.5, "redes_mu": 3.0, "redes_std": 1.8,
              "ans_base": 28, "dep_base": 24, "sol_base": 24, "sono_base": 62,
              "auto_base": 60, "cyber_pct": 0.12},
    "35-44": {"tela_mu": 5.5, "tela_std": 2.2, "redes_mu": 2.5, "redes_std": 1.5,
              "ans_base": 24, "dep_base": 20, "sol_base": 20, "sono_base": 65,
              "auto_base": 65, "cyber_pct": 0.08},
    "45-54": {"tela_mu": 4.5, "tela_std": 2.0, "redes_mu": 2.0, "redes_std": 1.2,
              "ans_base": 22, "dep_base": 18, "sol_base": 18, "sono_base": 68,
              "auto_base": 68, "cyber_pct": 0.05},
    "55-64": {"tela_mu": 3.5, "tela_std": 1.8, "redes_mu": 1.5, "redes_std": 1.0,
              "ans_base": 18, "dep_base": 15, "sol_base": 20, "sono_base": 60,
              "auto_base": 70, "cyber_pct": 0.03},
    "65+":   {"tela_mu": 2.5, "tela_std": 1.5, "redes_mu": 1.0, "redes_std": 0.8,
              "ans_base": 16, "dep_base": 14, "sol_base": 25, "sono_base": 55,
              "auto_base": 65, "cyber_pct": 0.02},
}

# Temas e vocabulários para posts públicos simulados
TEMAS_POSTS = {
    "ansiedade": {
        "palavras": ["ansiedade", "pânico", "preocupação", "angústia", "nervoso",
                     "anxiety", "worried", "panic", "overwhelmed", "terapia"],
        "sentimento_range": (-0.8, -0.1),
    },
    "depressão": {
        "palavras": ["depressão", "tristeza", "vazio", "sem motivação", "solidão",
                     "depression", "sadness", "hopeless", "lonely", "exausto"],
        "sentimento_range": (-0.9, -0.2),
    },
    "autoestima": {
        "palavras": ["autoestima", "comparação", "aparência", "insegurança", "corpo",
                     "self-esteem", "body image", "confidence", "filtro", "padrão"],
        "sentimento_range": (-0.7, 0.3),
    },
    "cyberbullying": {
        "palavras": ["cyberbullying", "assédio", "hate", "comentário", "ódio",
                     "hater", "tóxico", "cancelamento", "exposed", "bullying"],
        "sentimento_range": (-0.9, -0.3),
    },
    "sono": {
        "palavras": ["insônia", "sono", "madrugada", "tela", "melatonina",
                     "sleep", "scrolling", "doom scrolling", "cansado", "noite"],
        "sentimento_range": (-0.6, -0.05),
    },
    "bem_estar_digital": {
        "palavras": ["detox digital", "tempo de tela", "saúde mental", "equilíbrio",
                     "mindfulness", "desconectar", "screen time", "limites", "bem-estar",
                     "digital wellness"],
        "sentimento_range": (0.1, 0.9),
    },
    "solidão": {
        "palavras": ["solidão", "isolamento", "sozinho", "desconectado", "FOMO",
                     "loneliness", "isolated", "missing out", "alone", "vazio"],
        "sentimento_range": (-0.8, -0.1),
    },
    "positivo_redes": {
        "palavras": ["comunidade", "apoio", "conexão", "amigos", "inspiração",
                     "support", "belonging", "creative", "empowerment", "rede de apoio"],
        "sentimento_range": (0.3, 0.95),
    },
}

TEMPLATES_POSTS = [
    "Hoje estou sentindo muita {palavra1}. O uso constante de {plataforma} não ajuda.",
    "Percebi que depois de horas no {plataforma} minha {palavra1} piora muito.",
    "Alguém mais sente {palavra1} depois de ficar muito tempo no celular?",
    "Estudo mostra que {palavra1} está ligada ao uso excessivo de redes sociais.",
    "Fiz um detox de {plataforma} por uma semana e minha {palavra1} melhorou.",
    "A relação entre {palavra1} e {palavra2} precisa ser mais discutida.",
    "Pesquisa revela: {plataforma} pode intensificar sentimentos de {palavra1}.",
    "Precisamos falar sobre {palavra1} e o impacto do tempo de tela.",
    "Compartilhando minha experiência com {palavra1} depois de reduzir o uso de {plataforma}.",
    "Dados mostram aumento de {palavra1} entre jovens usuários de {plataforma}.",
    "Não consigo dormir sem ficar rolando o {plataforma}. {palavra1} batendo forte.",
    "Meu terapeuta disse que {palavra1} está diretamente ligada ao {plataforma}.",
    "Novo estudo: {palavra1} aumentou 60% entre adolescentes desde 2012.",
    "O algoritmo do {plataforma} é projetado para nos prender. Resultado: {palavra1}.",
    "Tirando um tempo para mim. {palavra1} não é brincadeira.",
]


# ─────────────────────────────────────────────────────────────────────
# Funções de criação do banco
# ─────────────────────────────────────────────────────────────────────

def criar_banco(conn):
    """Cria todas as tabelas do banco de dados."""
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS respondentes (
            id INTEGER PRIMARY KEY,
            faixa_etaria TEXT NOT NULL,
            sexo TEXT NOT NULL,
            pais TEXT NOT NULL,
            estado TEXT,
            ano INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS comportamento_digital (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_respondente INTEGER NOT NULL,
            horas_tela REAL NOT NULL,
            uso_redes_sociais REAL NOT NULL,
            uso_noturno INTEGER NOT NULL,
            tipo_plataforma TEXT NOT NULL,
            FOREIGN KEY (id_respondente) REFERENCES respondentes(id)
        );

        CREATE TABLE IF NOT EXISTS saude_mental (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_respondente INTEGER NOT NULL,
            ansiedade REAL NOT NULL,
            depressao REAL NOT NULL,
            solidao REAL NOT NULL,
            sono REAL NOT NULL,
            autoestima REAL NOT NULL,
            cyberbullying INTEGER NOT NULL,
            FOREIGN KEY (id_respondente) REFERENCES respondentes(id)
        );

        CREATE TABLE IF NOT EXISTS posts_publicos (
            id_post INTEGER PRIMARY KEY AUTOINCREMENT,
            plataforma TEXT NOT NULL,
            data TEXT NOT NULL,
            texto TEXT NOT NULL,
            score_sentimento REAL NOT NULL,
            tema TEXT NOT NULL,
            palavras_chave TEXT NOT NULL
        );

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
        );
    """)

    # Índices para performance
    cursor.executescript("""
        CREATE INDEX IF NOT EXISTS idx_resp_faixa ON respondentes(faixa_etaria);
        CREATE INDEX IF NOT EXISTS idx_resp_pais ON respondentes(pais);
        CREATE INDEX IF NOT EXISTS idx_resp_ano ON respondentes(ano);
        CREATE INDEX IF NOT EXISTS idx_comp_respondente ON comportamento_digital(id_respondente);
        CREATE INDEX IF NOT EXISTS idx_sm_respondente ON saude_mental(id_respondente);
        CREATE INDEX IF NOT EXISTS idx_posts_tema ON posts_publicos(tema);
        CREATE INDEX IF NOT EXISTS idx_posts_plataforma ON posts_publicos(plataforma);
        CREATE INDEX IF NOT EXISTS idx_posts_data ON posts_publicos(data);
    """)

    conn.commit()
    print("✓ Tabelas e índices criados com sucesso.")


def gerar_respondentes_batch(start_id, batch_size):
    """Gera um lote de respondentes."""
    faixas = np.random.choice(FAIXAS_ETARIAS, size=batch_size, p=FAIXAS_PESOS)
    sexos = np.random.choice(SEXOS, size=batch_size, p=SEXOS_PESOS)
    paises = np.random.choice(PAISES, size=batch_size)
    anos = np.random.choice(ANOS, size=batch_size, p=ANOS_PESOS)

    registros = []
    for i in range(batch_size):
        rid = start_id + i
        pais = paises[i]
        estado = None
        if pais == "Brasil":
            estado = np.random.choice(ESTADOS_BR, p=ESTADOS_BR_PESOS)

        registros.append((rid, faixas[i], sexos[i], pais, estado, int(anos[i])))

    return registros


def gerar_comportamento_e_saude(respondentes_batch):
    """
    Gera dados de comportamento digital e saúde mental com correlações realistas.
    Mais horas de tela → mais ansiedade/depressão/solidão, menos sono/autoestima.
    """
    comp_registros = []
    sm_registros = []

    for (rid, faixa, sexo, pais, estado, ano) in respondentes_batch:
        p = PARAMS_FAIXA[faixa]

        # Comportamento digital
        horas_tela = max(0.5, np.random.normal(p["tela_mu"], p["tela_std"]))
        uso_redes = max(0.0, min(horas_tela, np.random.normal(p["redes_mu"], p["redes_std"])))
        uso_noturno = 1 if np.random.random() < (0.3 + 0.07 * horas_tela) else 0
        plataforma = np.random.choice(PLATAFORMAS, p=PLATAFORMAS_PESOS)

        # Efeito pandemia (2020-2021): mais tempo de tela
        if ano in (2020, 2021):
            horas_tela *= 1.20
            uso_redes *= 1.15

        # Tendência temporal: aumento gradual
        fator_tempo = 1.0 + (ano - 2018) * 0.03
        horas_tela *= fator_tempo

        horas_tela = round(min(18, horas_tela), 1)
        uso_redes = round(min(horas_tela, uso_redes), 1)

        comp_registros.append((rid, horas_tela, uso_redes, uso_noturno, plataforma))

        # Saúde mental – com correlação ao uso de telas
        excesso_tela = max(0, horas_tela - 4)  # Acima de 4h considerado elevado

        # Ansiedade: base + efeito de tela + ruído
        ansiedade = p["ans_base"] + excesso_tela * 3.5 + np.random.normal(0, 10)

        # Depressão: base + efeito de redes sociais + ruído
        depressao = p["dep_base"] + excesso_tela * 3.0 + np.random.normal(0, 10)

        # Solidão: base + efeito + ruído
        solidao = p["sol_base"] + excesso_tela * 2.5 + np.random.normal(0, 8)

        # Sono: base - efeito negativo de tela noturna
        sono = p["sono_base"] - excesso_tela * 3.0 - uso_noturno * 12 + np.random.normal(0, 10)

        # Autoestima: base - efeito de redes
        autoestima = p["auto_base"] - uso_redes * 2.8 + np.random.normal(0, 10)

        # Instagram/TikTok: efeito mais negativo na autoestima (RSPH)
        if plataforma in ("Instagram", "TikTok"):
            autoestima -= 4
            ansiedade += 3

        # Cyberbullying: binário com probabilidade calibrada
        cyber_prob = p["cyber_pct"]
        if plataforma in ("Instagram", "TikTok", "Twitter/X"):
            cyber_prob *= 1.3
        cyberbullying = 1 if np.random.random() < cyber_prob else 0
        if cyberbullying:
            autoestima -= 10
            depressao += 8
            ansiedade += 6

        # Efeito de gênero (dados CDC/OMS: mulheres jovens mais afetadas)
        if sexo == "Feminino" and faixa in ("15-19", "20-24"):
            ansiedade += 5
            depressao += 4

        # Clamp 0-100
        ansiedade = round(np.clip(ansiedade, 0, 100), 1)
        depressao = round(np.clip(depressao, 0, 100), 1)
        solidao = round(np.clip(solidao, 0, 100), 1)
        sono = round(np.clip(sono, 0, 100), 1)
        autoestima = round(np.clip(autoestima, 0, 100), 1)

        sm_registros.append((rid, ansiedade, depressao, solidao, sono, autoestima, cyberbullying))

    return comp_registros, sm_registros


def gerar_posts_batch(n_posts, start_date, end_date):
    """Gera posts públicos simulados com sentimento e temas."""
    registros = []
    temas_list = list(TEMAS_POSTS.keys())
    temas_pesos = [0.18, 0.18, 0.12, 0.12, 0.10, 0.10, 0.10, 0.10]

    delta_days = (end_date - start_date).days

    for _ in range(n_posts):
        tema = np.random.choice(temas_list, p=temas_pesos)
        info = TEMAS_POSTS[tema]

        plataforma = np.random.choice(PLATAFORMAS, p=PLATAFORMAS_PESOS)
        data = start_date + timedelta(days=random.randint(0, delta_days))

        # Gerar texto do post
        palavras = info["palavras"]
        template = random.choice(TEMPLATES_POSTS)
        texto = template.format(
            palavra1=random.choice(palavras[:5]),
            palavra2=random.choice(palavras[5:]) if len(palavras) > 5 else random.choice(palavras),
            plataforma=plataforma
        )

        # Score de sentimento
        lo, hi = info["sentimento_range"]
        sentimento = round(np.random.uniform(lo, hi), 3)

        # Palavras-chave (3-5 do tema)
        n_kw = random.randint(3, min(5, len(palavras)))
        keywords = ",".join(random.sample(palavras, n_kw))

        registros.append((
            plataforma,
            data.strftime("%Y-%m-%d"),
            texto,
            sentimento,
            tema,
            keywords
        ))

    return registros


def mostrar_progresso(atual, total, inicio, etapa=""):
    """Mostra barra de progresso no terminal."""
    pct = atual / total * 100
    elapsed = time.time() - inicio
    rate = atual / elapsed if elapsed > 0 else 0
    eta = (total - atual) / rate if rate > 0 else 0

    bar_len = 30
    filled = int(bar_len * atual / total)
    bar = "█" * filled + "░" * (bar_len - filled)

    sys.stdout.write(
        f"\r  {etapa} [{bar}] {pct:5.1f}% | "
        f"{atual:,}/{total:,} | "
        f"{rate:,.0f}/s | "
        f"ETA: {eta:.0f}s  "
    )
    sys.stdout.flush()


def main():
    print("=" * 60)
    print("🧠 GERADOR DE DADOS REALISTAS")
    print("   Saúde Mental & Redes Sociais")
    print("=" * 60)
    print(f"  Respondentes: {N_RESPONDENTES:,}")
    print(f"  Posts: {N_POSTS:,}")
    print(f"  Batch size: {BATCH_SIZE:,}")
    print(f"  Banco: {DB_PATH}")
    print()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-512000")  # 500MB cache
    conn.execute("PRAGMA temp_store=MEMORY")

    criar_banco(conn)

    # ── Gerar respondentes + comportamento + saúde mental ─────────
    print("\n📊 Gerando respondentes, comportamento digital e saúde mental...")
    t0 = time.time()
    cursor = conn.cursor()

    for batch_start in range(0, N_RESPONDENTES, BATCH_SIZE):
        batch_end = min(batch_start + BATCH_SIZE, N_RESPONDENTES)
        actual_batch_size = batch_end - batch_start

        # Gerar respondentes
        resp_batch = gerar_respondentes_batch(batch_start + 1, actual_batch_size)

        # Gerar comportamento e saúde mental correlacionados
        comp_batch, sm_batch = gerar_comportamento_e_saude(resp_batch)

        # Inserir no banco
        cursor.executemany(
            "INSERT OR REPLACE INTO respondentes VALUES (?, ?, ?, ?, ?, ?)",
            resp_batch
        )
        cursor.executemany(
            "INSERT INTO comportamento_digital (id_respondente, horas_tela, uso_redes_sociais, uso_noturno, tipo_plataforma) VALUES (?, ?, ?, ?, ?)",
            comp_batch
        )
        cursor.executemany(
            "INSERT INTO saude_mental (id_respondente, ansiedade, depressao, solidao, sono, autoestima, cyberbullying) VALUES (?, ?, ?, ?, ?, ?, ?)",
            sm_batch
        )
        conn.commit()

        mostrar_progresso(batch_end, N_RESPONDENTES, t0, "Respondentes")

    print(f"\n  ✓ {N_RESPONDENTES:,} respondentes gerados em {time.time()-t0:.1f}s")

    # ── Gerar posts públicos ──────────────────────────────────────
    print("\n📝 Gerando posts públicos simulados...")
    t1 = time.time()

    start_date = datetime(2018, 1, 1)
    end_date = datetime(2025, 12, 31)

    for batch_start in range(0, N_POSTS, BATCH_SIZE):
        batch_end = min(batch_start + BATCH_SIZE, N_POSTS)
        actual = batch_end - batch_start

        posts_batch = gerar_posts_batch(actual, start_date, end_date)
        cursor.executemany(
            "INSERT INTO posts_publicos (plataforma, data, texto, score_sentimento, tema, palavras_chave) VALUES (?, ?, ?, ?, ?, ?)",
            posts_batch
        )
        conn.commit()

        mostrar_progresso(batch_end, N_POSTS, t1, "Posts       ")

    print(f"\n  ✓ {N_POSTS:,} posts gerados em {time.time()-t1:.1f}s")

    # ── Verificação ───────────────────────────────────────────────
    print("\n📋 Verificação do banco de dados:")
    for tabela in ["respondentes", "comportamento_digital", "saude_mental", "posts_publicos", "fontes_pesquisa"]:
        count = cursor.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
        print(f"  • {tabela}: {count:,} registros")

    conn.close()

    # Tamanho do arquivo
    size_mb = os.path.getsize(DB_PATH) / (1024 * 1024)
    print(f"\n  📁 Tamanho do banco: {size_mb:.1f} MB")

    print(f"\n{'=' * 60}")
    print("✅ GERAÇÃO CONCLUÍDA COM SUCESSO!")
    print(f"{'=' * 60}")
    print(f"  Tempo total: {time.time()-t0:.1f}s")
    print(f"  Arquivo: {DB_PATH}")


if __name__ == "__main__":
    main()
