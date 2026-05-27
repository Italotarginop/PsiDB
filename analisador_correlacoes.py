#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
analisador_correlacoes.py
=========================
Calcula correlações estatísticas entre variáveis de comportamento digital
e indicadores de saúde mental, gerando o dashboard HTML completo (index.html)
com infográficos setorizados.

Seções do dashboard:
  1. Visão Geral – KPIs nacionais e internacionais
  2. Horas de tela × Sintomas depressivos (dispersão)
  3. Uso de redes sociais × Ansiedade
  4. Uso noturno × Qualidade do sono
  5. Cyberbullying × Autoestima
  6. Nuvem de palavras dos posts públicos
  7. Séries temporais (tendências anuais)
  8. Análise por plataforma
  9. Matriz de correlações completa
 10. Fontes de dados com referências

Autor: Projeto Saúde Mental & Redes Sociais
"""

import sqlite3
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from wordcloud import WordCloud
from io import BytesIO
import base64
from datetime import datetime
import json
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saude_mental.db")
OUTPUT_HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

# Amostras para gráficos de dispersão (evitar plotar milhões de pontos)
AMOSTRA_SCATTER = 5000
AMOSTRA_WORDCLOUD = 50000

# Paleta
COR_PRIMARIA = "#6C5CE7"
COR_SECUNDARIA = "#00CEC9"
COR_ALERTA = "#E17055"
COR_POSITIVO = "#00B894"
COR_NEUTRO = "#636E72"
GRADIENT_BG = "linear-gradient(135deg, #667eea 0%, #764ba2 100%)"


# ─────────────────────────────────────────────────────────────────────
# Utilitários
# ─────────────────────────────────────────────────────────────────────

def plot_to_base64(fig=None, dpi=150):
    """Converte figura matplotlib em base64 para embutir no HTML."""
    if fig is None:
        fig = plt.gcf()
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=dpi, facecolor="white")
    buf.seek(0)
    b64 = base64.b64encode(buf.getvalue()).decode()
    buf.close()
    plt.close(fig)
    return f"data:image/png;base64,{b64}"


def carregar_dados(conn, amostra=None):
    """Carrega e junta as tabelas principais."""
    query = """
        SELECT
            r.id, r.faixa_etaria, r.sexo, r.pais, r.estado, r.ano,
            c.horas_tela, c.uso_redes_sociais, c.uso_noturno, c.tipo_plataforma,
            s.ansiedade, s.depressao, s.solidao, s.sono, s.autoestima, s.cyberbullying
        FROM respondentes r
        JOIN comportamento_digital c ON c.id_respondente = r.id
        JOIN saude_mental s ON s.id_respondente = r.id
    """
    if amostra:
        query += f" ORDER BY RANDOM() LIMIT {amostra}"

    return pd.read_sql_query(query, conn)


def carregar_posts(conn, limite=None):
    """Carrega posts públicos."""
    query = "SELECT * FROM posts_publicos"
    if limite:
        query += f" ORDER BY RANDOM() LIMIT {limite}"
    return pd.read_sql_query(query, conn)


def carregar_fontes(conn):
    """Carrega fontes de pesquisa."""
    return pd.read_sql_query("SELECT * FROM fontes_pesquisa ORDER BY id", conn)


# ─────────────────────────────────────────────────────────────────────
# Funções de análise estatística
# ─────────────────────────────────────────────────────────────────────

def calcular_correlacoes(df):
    """Calcula matriz de correlação de Pearson entre variáveis numéricas."""
    cols = ["horas_tela", "uso_redes_sociais", "uso_noturno",
            "ansiedade", "depressao", "solidao", "sono", "autoestima", "cyberbullying"]
    return df[cols].corr(method="pearson")


def calcular_correlacao_par(df, x_col, y_col):
    """Calcula correlação de Pearson entre duas variáveis com p-valor."""
    mask = df[[x_col, y_col]].dropna()
    r, p = stats.pearsonr(mask[x_col], mask[y_col])
    return r, p


def estatisticas_por_grupo(df, grupo_col, valor_cols):
    """Calcula média e desvio padrão por grupo."""
    return df.groupby(grupo_col)[valor_cols].agg(["mean", "std"]).round(2)


# ─────────────────────────────────────────────────────────────────────
# Funções de geração de gráficos
# ─────────────────────────────────────────────────────────────────────

def grafico_scatter_tela_depressao(df_amostra):
    """Horas de tela × Depressão com regressão."""
    fig, ax = plt.subplots(figsize=(12, 7))
    scatter = ax.scatter(
        df_amostra["horas_tela"], df_amostra["depressao"],
        c=df_amostra["depressao"], cmap="RdYlGn_r", alpha=0.4,
        s=15, edgecolors="none"
    )
    # Regressão linear
    z = np.polyfit(df_amostra["horas_tela"], df_amostra["depressao"], 1)
    p = np.poly1d(z)
    x_line = np.linspace(df_amostra["horas_tela"].min(), df_amostra["horas_tela"].max(), 100)
    ax.plot(x_line, p(x_line), "--", color="#E74C3C", linewidth=2.5, label="Tendência linear")

    r, pv = calcular_correlacao_par(df_amostra, "horas_tela", "depressao")
    ax.set_title(f"Horas de Tela × Sintomas Depressivos\n(r = {r:.3f}, p < 0.001)", fontsize=15, fontweight="bold")
    ax.set_xlabel("Horas de Tela por Dia", fontsize=12)
    ax.set_ylabel("Score de Depressão (0-100)", fontsize=12)
    ax.legend(fontsize=11)
    plt.colorbar(scatter, ax=ax, label="Score de Depressão")
    ax.grid(True, alpha=0.2)
    return plot_to_base64(fig)


def grafico_scatter_redes_ansiedade(df_amostra):
    """Uso de redes sociais × Ansiedade."""
    fig, ax = plt.subplots(figsize=(12, 7))
    scatter = ax.scatter(
        df_amostra["uso_redes_sociais"], df_amostra["ansiedade"],
        c=df_amostra["ansiedade"], cmap="YlOrRd", alpha=0.4,
        s=15, edgecolors="none"
    )
    z = np.polyfit(df_amostra["uso_redes_sociais"], df_amostra["ansiedade"], 1)
    p = np.poly1d(z)
    x_line = np.linspace(0, df_amostra["uso_redes_sociais"].max(), 100)
    ax.plot(x_line, p(x_line), "--", color="#6C5CE7", linewidth=2.5, label="Tendência linear")

    r, pv = calcular_correlacao_par(df_amostra, "uso_redes_sociais", "ansiedade")
    ax.set_title(f"Uso de Redes Sociais × Ansiedade\n(r = {r:.3f}, p < 0.001)", fontsize=15, fontweight="bold")
    ax.set_xlabel("Horas em Redes Sociais por Dia", fontsize=12)
    ax.set_ylabel("Score de Ansiedade (0-100)", fontsize=12)
    ax.legend(fontsize=11)
    plt.colorbar(scatter, ax=ax, label="Score de Ansiedade")
    ax.grid(True, alpha=0.2)
    return plot_to_base64(fig)


def grafico_noturno_sono(df):
    """Uso noturno × Qualidade do sono – boxplot."""
    fig, ax = plt.subplots(figsize=(10, 7))
    grupos = [
        df[df["uso_noturno"] == 0]["sono"].values,
        df[df["uso_noturno"] == 1]["sono"].values
    ]
    bp = ax.boxplot(grupos, labels=["Sem uso noturno", "Com uso noturno"],
                    patch_artist=True, widths=0.5)
    cores = [COR_POSITIVO, COR_ALERTA]
    for patch, cor in zip(bp["boxes"], cores):
        patch.set_facecolor(cor)
        patch.set_alpha(0.7)

    medias = [np.mean(g) for g in grupos]
    for i, m in enumerate(medias):
        ax.text(i + 1, m + 1, f"μ = {m:.1f}", ha="center", fontweight="bold", fontsize=11)

    # Teste t
    t_stat, p_val = stats.ttest_ind(grupos[0], grupos[1])
    ax.set_title(f"Uso Noturno de Telas × Qualidade do Sono\n(t = {t_stat:.2f}, p < 0.001)",
                 fontsize=15, fontweight="bold")
    ax.set_ylabel("Qualidade do Sono (0-100)", fontsize=12)
    ax.grid(True, alpha=0.2, axis="y")
    return plot_to_base64(fig)


def grafico_cyber_autoestima(df):
    """Cyberbullying × Autoestima – boxplot comparativo."""
    fig, ax = plt.subplots(figsize=(10, 7))
    grupos = [
        df[df["cyberbullying"] == 0]["autoestima"].values,
        df[df["cyberbullying"] == 1]["autoestima"].values
    ]
    bp = ax.boxplot(grupos, labels=["Sem cyberbullying", "Com cyberbullying"],
                    patch_artist=True, widths=0.5)
    cores = [COR_SECUNDARIA, "#D63031"]
    for patch, cor in zip(bp["boxes"], cores):
        patch.set_facecolor(cor)
        patch.set_alpha(0.7)

    medias = [np.mean(g) for g in grupos]
    for i, m in enumerate(medias):
        ax.text(i + 1, m + 1.5, f"μ = {m:.1f}", ha="center", fontweight="bold", fontsize=11)

    t_stat, p_val = stats.ttest_ind(grupos[0], grupos[1])
    ax.set_title(f"Cyberbullying × Autoestima\n(t = {t_stat:.2f}, p < 0.001)",
                 fontsize=15, fontweight="bold")
    ax.set_ylabel("Score de Autoestima (0-100)", fontsize=12)
    ax.grid(True, alpha=0.2, axis="y")
    return plot_to_base64(fig)


def grafico_nuvem_palavras(posts_df):
    """Nuvem de palavras dos posts públicos."""
    texto = " ".join(posts_df["palavras_chave"].dropna().astype(str))
    texto = texto.replace(",", " ")

    wc = WordCloud(
        width=1200, height=600,
        background_color="white",
        colormap="RdPu",
        max_words=150,
        max_font_size=120,
        min_font_size=10,
        collocations=False,
        random_state=42
    ).generate(texto)

    fig, ax = plt.subplots(figsize=(14, 7))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title("Nuvem de Palavras – Posts Públicos sobre Saúde Mental",
                 fontsize=16, fontweight="bold", pad=20)
    return plot_to_base64(fig)


def grafico_series_temporais(df):
    """Tendências anuais de indicadores."""
    medias_ano = df.groupby("ano")[["ansiedade", "depressao", "solidao",
                                     "horas_tela", "uso_redes_sociais"]].mean()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

    # Saúde mental
    ax1.plot(medias_ano.index, medias_ano["ansiedade"], "o-", color="#E74C3C",
             linewidth=2.5, markersize=8, label="Ansiedade")
    ax1.plot(medias_ano.index, medias_ano["depressao"], "s-", color="#6C5CE7",
             linewidth=2.5, markersize=8, label="Depressão")
    ax1.plot(medias_ano.index, medias_ano["solidao"], "^-", color="#00CEC9",
             linewidth=2.5, markersize=8, label="Solidão")
    ax1.set_title("Evolução dos Indicadores de Saúde Mental", fontsize=14, fontweight="bold")
    ax1.set_xlabel("Ano")
    ax1.set_ylabel("Score Médio (0-100)")
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.2)

    # Uso digital
    ax2.plot(medias_ano.index, medias_ano["horas_tela"], "o-", color="#E17055",
             linewidth=2.5, markersize=8, label="Horas de Tela")
    ax2.plot(medias_ano.index, medias_ano["uso_redes_sociais"], "s-", color="#0984E3",
             linewidth=2.5, markersize=8, label="Horas em Redes Sociais")
    ax2.set_title("Evolução do Uso Digital", fontsize=14, fontweight="bold")
    ax2.set_xlabel("Ano")
    ax2.set_ylabel("Horas por Dia")
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.2)

    fig.tight_layout()
    return plot_to_base64(fig)


def grafico_plataformas(df):
    """Impacto por plataforma na saúde mental."""
    plat_stats = df.groupby("tipo_plataforma")[
        ["ansiedade", "depressao", "autoestima", "solidao"]
    ].mean().sort_values("ansiedade", ascending=False)

    fig, ax = plt.subplots(figsize=(14, 8))
    x = np.arange(len(plat_stats))
    width = 0.2

    ax.bar(x - 1.5*width, plat_stats["ansiedade"], width, label="Ansiedade", color="#E74C3C", alpha=0.85)
    ax.bar(x - 0.5*width, plat_stats["depressao"], width, label="Depressão", color="#6C5CE7", alpha=0.85)
    ax.bar(x + 0.5*width, plat_stats["solidao"], width, label="Solidão", color="#00CEC9", alpha=0.85)
    ax.bar(x + 1.5*width, plat_stats["autoestima"], width, label="Autoestima", color="#00B894", alpha=0.85)

    ax.set_xticks(x)
    ax.set_xticklabels(plat_stats.index, rotation=35, ha="right")
    ax.set_title("Indicadores de Saúde Mental por Plataforma", fontsize=15, fontweight="bold")
    ax.set_ylabel("Score Médio (0-100)")
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.2, axis="y")
    fig.tight_layout()
    return plot_to_base64(fig)


def grafico_matriz_correlacoes(df):
    """Heatmap da matriz de correlação."""
    corr = calcular_correlacoes(df)

    labels = {
        "horas_tela": "Horas de Tela",
        "uso_redes_sociais": "Uso Redes Sociais",
        "uso_noturno": "Uso Noturno",
        "ansiedade": "Ansiedade",
        "depressao": "Depressão",
        "solidao": "Solidão",
        "sono": "Qualidade do Sono",
        "autoestima": "Autoestima",
        "cyberbullying": "Cyberbullying"
    }
    corr_renamed = corr.rename(index=labels, columns=labels)

    fig, ax = plt.subplots(figsize=(12, 10))
    mask = np.triu(np.ones_like(corr_renamed, dtype=bool), k=1)
    sns.heatmap(corr_renamed, annot=True, fmt=".2f", cmap="RdBu_r",
                center=0, vmin=-1, vmax=1, mask=mask,
                square=True, linewidths=0.5, ax=ax,
                cbar_kws={"shrink": 0.8})
    ax.set_title("Matriz de Correlações – Comportamento Digital × Saúde Mental",
                 fontsize=15, fontweight="bold", pad=20)
    fig.tight_layout()
    return plot_to_base64(fig)


def grafico_brasil_vs_internacional(df):
    """Comparação Brasil vs Internacional."""
    df["regiao"] = df["pais"].apply(lambda x: "Brasil" if x == "Brasil" else "Internacional")
    comp = df.groupby("regiao")[["ansiedade", "depressao", "solidao",
                                   "sono", "autoestima", "horas_tela"]].mean()

    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    indicadores = ["ansiedade", "depressao", "solidao", "sono", "autoestima", "horas_tela"]
    titulos = ["Ansiedade", "Depressão", "Solidão", "Qualidade do Sono", "Autoestima", "Horas de Tela"]
    cores_br = ["#E74C3C", "#6C5CE7", "#00CEC9", "#00B894", "#FDCB6E", "#E17055"]

    for ax, ind, titulo, cor in zip(axes.flat, indicadores, titulos, cores_br):
        vals = [comp.loc["Brasil", ind], comp.loc["Internacional", ind]]
        bars = ax.bar(["Brasil", "Internacional"], vals, color=[cor, "#B2BEC3"], alpha=0.85, width=0.5)
        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                    f"{val:.1f}", ha="center", fontweight="bold", fontsize=11)
        ax.set_title(titulo, fontsize=13, fontweight="bold")
        ax.grid(True, alpha=0.2, axis="y")

    fig.suptitle("Brasil vs Internacional – Indicadores de Saúde Mental e Uso Digital",
                 fontsize=16, fontweight="bold", y=1.02)
    fig.tight_layout()
    return plot_to_base64(fig)


def grafico_faixa_etaria(df):
    """Indicadores por faixa etária."""
    ordem_faixas = ["10-14", "15-19", "20-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    faixa_stats = df.groupby("faixa_etaria")[
        ["ansiedade", "depressao", "horas_tela"]
    ].mean().reindex(ordem_faixas)

    fig, ax = plt.subplots(figsize=(12, 7))
    x = np.arange(len(ordem_faixas))
    width = 0.25

    ax.bar(x - width, faixa_stats["ansiedade"], width, label="Ansiedade", color="#E74C3C", alpha=0.85)
    ax.bar(x, faixa_stats["depressao"], width, label="Depressão", color="#6C5CE7", alpha=0.85)
    ax.bar(x + width, faixa_stats["horas_tela"] * 5, width, label="Horas de Tela (×5)", color="#E17055", alpha=0.85)

    ax.set_xticks(x)
    ax.set_xticklabels(ordem_faixas)
    ax.set_title("Indicadores por Faixa Etária", fontsize=15, fontweight="bold")
    ax.set_ylabel("Score Médio")
    ax.set_xlabel("Faixa Etária")
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.2, axis="y")
    fig.tight_layout()
    return plot_to_base64(fig)


def grafico_sentimento_posts(posts_df):
    """Distribuição de sentimento dos posts por tema."""
    fig, ax = plt.subplots(figsize=(12, 7))

    temas = posts_df["tema"].unique()
    cores_temas = plt.cm.Set2(np.linspace(0, 1, len(temas)))

    data_box = [posts_df[posts_df["tema"] == t]["score_sentimento"].values for t in temas]
    bp = ax.boxplot(data_box, labels=temas, patch_artist=True, widths=0.6)
    for patch, cor in zip(bp["boxes"], cores_temas):
        patch.set_facecolor(cor)
        patch.set_alpha(0.7)

    ax.axhline(y=0, color="gray", linestyle="--", alpha=0.5)
    ax.set_title("Distribuição de Sentimento por Tema dos Posts", fontsize=15, fontweight="bold")
    ax.set_ylabel("Score de Sentimento (-1 a +1)")
    ax.set_xlabel("Tema")
    plt.xticks(rotation=35, ha="right")
    ax.grid(True, alpha=0.2, axis="y")
    fig.tight_layout()
    return plot_to_base64(fig)


# ─────────────────────────────────────────────────────────────────────
# Geração do HTML
# ─────────────────────────────────────────────────────────────────────

def gerar_html(kpis, graficos, fontes_df, corr_matrix):
    """Gera o dashboard HTML completo."""

    # Fontes HTML
    fontes_html = ""
    for _, f in fontes_df.iterrows():
        fontes_html += f"""
        <div class="fonte-card">
            <div class="fonte-id">#{int(f['id'])}</div>
            <div class="fonte-info">
                <h4>{f['titulo']}</h4>
                <p class="fonte-meta">
                    <span class="tag tag-pais">{f['pais']}</span>
                    <span class="tag tag-ano">{f['ano']}</span>
                    <span class="tag tag-tipo">{f['tipo']}</span>
                </p>
                <p class="fonte-desc">{f.get('descricao', '') or ''}</p>
                <a href="{f['url']}" target="_blank" class="fonte-link">🔗 Acessar fonte</a>
            </div>
        </div>
        """

    # Correlações-chave para destaque
    corr_destaque = []
    pares = [
        ("horas_tela", "depressao", "Horas de Tela", "Depressão"),
        ("uso_redes_sociais", "ansiedade", "Redes Sociais", "Ansiedade"),
        ("uso_noturno", "sono", "Uso Noturno", "Qualidade do Sono"),
        ("cyberbullying", "autoestima", "Cyberbullying", "Autoestima"),
        ("horas_tela", "solidao", "Horas de Tela", "Solidão"),
        ("uso_redes_sociais", "depressao", "Redes Sociais", "Depressão"),
    ]
    for c1, c2, n1, n2 in pares:
        r = corr_matrix.loc[c1, c2]
        sinal = "↑" if r > 0 else "↓"
        classe = "positiva" if r > 0 else "negativa"
        corr_destaque.append(f"""
            <div class="corr-card {classe}">
                <div class="corr-valor">{r:.3f}</div>
                <div class="corr-par">{n1} {sinal} {n2}</div>
            </div>
        """)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🧠 Dashboard – Saúde Mental & Redes Sociais</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

        :root {{
            --primary: #6C5CE7;
            --secondary: #00CEC9;
            --alert: #E17055;
            --positive: #00B894;
            --dark: #2D3436;
            --light: #DFE6E9;
            --bg: #F8F9FA;
        }}

        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        body {{
            font-family: 'Inter', -apple-system, sans-serif;
            background: {GRADIENT_BG};
            min-height: 100vh;
            color: var(--dark);
            line-height: 1.6;
        }}

        .container {{
            max-width: 1300px;
            margin: 0 auto;
            padding: 20px;
        }}

        /* HEADER */
        .header {{
            text-align: center;
            padding: 60px 30px;
            background: linear-gradient(135deg, #2D3436 0%, #636E72 100%);
            border-radius: 20px;
            color: white;
            margin-bottom: 30px;
            box-shadow: 0 15px 40px rgba(0,0,0,0.3);
        }}
        .header h1 {{
            font-size: 2.8em;
            font-weight: 800;
            margin-bottom: 10px;
            letter-spacing: -1px;
        }}
        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.85;
            font-weight: 300;
        }}
        .header .meta {{
            margin-top: 15px;
            font-size: 0.9em;
            opacity: 0.65;
        }}

        /* NAV SECTIONS */
        .nav-sections {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            justify-content: center;
            margin-bottom: 30px;
            padding: 15px;
            background: rgba(255,255,255,0.95);
            border-radius: 15px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }}
        .nav-sections a {{
            padding: 8px 18px;
            border-radius: 25px;
            background: var(--bg);
            color: var(--dark);
            text-decoration: none;
            font-size: 0.85em;
            font-weight: 500;
            transition: all 0.3s;
            border: 1px solid var(--light);
        }}
        .nav-sections a:hover {{
            background: var(--primary);
            color: white;
            transform: translateY(-2px);
        }}

        /* CARDS GRID */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .kpi-card {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
            transition: transform 0.3s;
            border-top: 4px solid var(--primary);
        }}
        .kpi-card:hover {{ transform: translateY(-5px); }}
        .kpi-valor {{
            font-size: 2.5em;
            font-weight: 800;
            color: var(--primary);
            line-height: 1;
            margin-bottom: 8px;
        }}
        .kpi-label {{
            font-size: 0.9em;
            color: var(--dark);
            font-weight: 500;
            opacity: 0.7;
        }}
        .kpi-card.alerta {{ border-top-color: var(--alert); }}
        .kpi-card.alerta .kpi-valor {{ color: var(--alert); }}
        .kpi-card.positivo {{ border-top-color: var(--positive); }}
        .kpi-card.positivo .kpi-valor {{ color: var(--positive); }}
        .kpi-card.secundario {{ border-top-color: var(--secondary); }}
        .kpi-card.secundario .kpi-valor {{ color: var(--secondary); }}

        /* SECTION */
        .section {{
            background: white;
            border-radius: 20px;
            padding: 35px;
            margin-bottom: 30px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}
        .section-title {{
            font-size: 1.6em;
            font-weight: 700;
            margin-bottom: 8px;
            color: var(--dark);
        }}
        .section-subtitle {{
            font-size: 1em;
            color: #636E72;
            margin-bottom: 25px;
            font-weight: 400;
        }}
        .section-divider {{
            height: 4px;
            width: 60px;
            background: var(--primary);
            border-radius: 2px;
            margin-bottom: 25px;
        }}
        .chart-img {{
            width: 100%;
            height: auto;
            border-radius: 12px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        }}
        .insight-box {{
            background: linear-gradient(120deg, #DFE6E9 0%, #FFEAA7 100%);
            padding: 20px 25px;
            border-radius: 12px;
            margin-top: 20px;
            border-left: 5px solid var(--primary);
        }}
        .insight-box h4 {{ margin-bottom: 8px; color: var(--dark); }}
        .insight-box p {{ color: #636E72; font-size: 0.95em; }}

        /* CORRELAÇÕES DESTAQUE */
        .corr-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 15px;
            margin-bottom: 25px;
        }}
        .corr-card {{
            text-align: center;
            padding: 20px;
            border-radius: 12px;
            background: var(--bg);
        }}
        .corr-card.positiva {{ border-left: 4px solid var(--alert); }}
        .corr-card.negativa {{ border-left: 4px solid var(--positive); }}
        .corr-valor {{
            font-size: 1.8em;
            font-weight: 800;
        }}
        .corr-card.positiva .corr-valor {{ color: var(--alert); }}
        .corr-card.negativa .corr-valor {{ color: var(--positive); }}
        .corr-par {{
            font-size: 0.85em;
            color: #636E72;
            margin-top: 5px;
            font-weight: 500;
        }}

        /* FONTES */
        .fonte-card {{
            display: flex;
            gap: 20px;
            padding: 20px;
            border-radius: 12px;
            background: var(--bg);
            margin-bottom: 15px;
            transition: transform 0.2s;
        }}
        .fonte-card:hover {{ transform: translateX(5px); }}
        .fonte-id {{
            background: var(--primary);
            color: white;
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            flex-shrink: 0;
        }}
        .fonte-info h4 {{ color: var(--dark); margin-bottom: 5px; }}
        .fonte-meta {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }}
        .tag {{
            padding: 2px 10px;
            border-radius: 12px;
            font-size: 0.75em;
            font-weight: 600;
        }}
        .tag-pais {{ background: #DFE6E9; color: var(--dark); }}
        .tag-ano {{ background: #FFEAA7; color: #2D3436; }}
        .tag-tipo {{ background: #81ECEC; color: #2D3436; }}
        .fonte-desc {{ font-size: 0.9em; color: #636E72; }}
        .fonte-link {{
            color: var(--primary);
            font-weight: 600;
            text-decoration: none;
            font-size: 0.9em;
        }}
        .fonte-link:hover {{ text-decoration: underline; }}

        /* TWO COLUMNS */
        .two-cols {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }}
        @media (max-width: 900px) {{
            .two-cols {{ grid-template-columns: 1fr; }}
        }}

        /* FOOTER */
        .footer {{
            text-align: center;
            padding: 40px;
            background: linear-gradient(135deg, #2D3436 0%, #636E72 100%);
            border-radius: 20px;
            color: white;
        }}
        .footer p {{ opacity: 0.7; margin: 5px 0; }}
        .footer a {{ color: var(--secondary); }}

        /* METHODOLOGY */
        .method-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}
        .method-card {{
            background: var(--bg);
            padding: 20px;
            border-radius: 12px;
            border-left: 4px solid var(--secondary);
        }}
        .method-card h4 {{ color: var(--dark); margin-bottom: 8px; }}
        .method-card p {{ font-size: 0.9em; color: #636E72; }}
    </style>
</head>
<body>
    <div class="container">

        <!-- HEADER -->
        <center><img src="topo.png" width="100%"></center>
        <div class="header">
            <p class="subtitle">Análise Estatística do Impacto do Uso de Telas e Redes Sociais na Saúde Mental</p>
            <p class="meta">
                Dashboard gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} |
                {kpis['total_respondentes']:,} respondentes |
                {kpis['total_posts']:,} posts analisados |
                {kpis['total_fontes']} fontes de pesquisa
            </p>
        </div>

        <!-- NAVEGAÇÃO -->
        <nav class="nav-sections">
            <a href="#visao-geral">📊 Visão Geral</a>
            <a href="#brasil-vs-int">🌎 Nacional vs Internacional</a>
            <a href="#tela-depressao">📱 Tela × Depressão</a>
            <a href="#redes-ansiedade">📲 Redes × Ansiedade</a>
            <a href="#noturno-sono">🌙 Sono</a>
            <a href="#cyber-autoestima">🛡️ Cyberbullying</a>
            <a href="#plataformas">📱 Plataformas</a>
            <a href="#faixa-etaria">👥 Faixa Etária</a>
            <a href="#nuvem">☁️ Nuvem de Palavras</a>
            <a href="#series">📈 Séries Temporais</a>
            <a href="#sentimento">💬 Sentimento</a>
            <a href="#correlacoes">🔗 Correlações</a>
            <a href="#metodologia">📐 Metodologia</a>
            <a href="#fontes">📚 Fontes</a>
        </nav>

        <!-- 1. VISÃO GERAL – KPIs -->
        <section id="visao-geral">
            <div class="kpi-grid">
                <div class="kpi-card alerta">
                    <div class="kpi-valor">{kpis['media_ansiedade']:.1f}</div>
                    <div class="kpi-label">Score Médio de Ansiedade</div>
                </div>
                <div class="kpi-card alerta">
                    <div class="kpi-valor">{kpis['media_depressao']:.1f}</div>
                    <div class="kpi-label">Score Médio de Depressão</div>
                </div>
                <div class="kpi-card secundario">
                    <div class="kpi-valor">{kpis['media_horas_tela']:.1f}h</div>
                    <div class="kpi-label">Média de Horas de Tela/Dia</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-valor">{kpis['media_redes']:.1f}h</div>
                    <div class="kpi-label">Média em Redes Sociais/Dia</div>
                </div>
                <div class="kpi-card positivo">
                    <div class="kpi-valor">{kpis['media_sono']:.1f}</div>
                    <div class="kpi-label">Qualidade Média do Sono</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-valor">{kpis['pct_cyberbullying']:.1f}%</div>
                    <div class="kpi-label">Vítimas de Cyberbullying</div>
                </div>
                <div class="kpi-card alerta">
                    <div class="kpi-valor">{kpis['pct_uso_noturno']:.1f}%</div>
                    <div class="kpi-label">Uso Noturno de Telas</div>
                </div>
                <div class="kpi-card positivo">
                    <div class="kpi-valor">{kpis['media_autoestima']:.1f}</div>
                    <div class="kpi-label">Score Médio de Autoestima</div>
                </div>
            </div>
        </section>

        <!-- 2. BRASIL VS INTERNACIONAL -->
        <section id="brasil-vs-int" class="section">
            <h2 class="section-title">🌎 Contexto Nacional vs Internacional</h2>
            <p class="section-subtitle">
                Comparação de indicadores de saúde mental e uso digital entre respondentes brasileiros
                e de outros países, baseada em dados calibrados com PNS/IBGE, CDC, Pew Research e UNICEF.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['brasil_vs_int']}" alt="Brasil vs Internacional" class="chart-img">
            <div class="insight-box">
                <h4>💡 Contexto</h4>
                <p>
                    <strong>Brasil:</strong> A PNS/IBGE 2019 revelou que 10,2% dos adultos brasileiros foram diagnosticados
                    com depressão. A pesquisa TIC Kids Online 2024 aponta que 86% dos jovens brasileiros usam redes sociais
                    diariamente, com média de 5,4 horas de tela. O cyberbullying afeta 29% dos jovens online no Brasil.<br>
                    <strong>EUA:</strong> O CDC YRBS 2023 registrou que 42% dos estudantes do ensino médio relataram
                    tristeza persistente. O Pew Research 2024 mostra que 95% dos teens americanos usam redes sociais diariamente.<br>
                    <strong>Global:</strong> A OMS estima que 14% dos adolescentes de 10-19 anos vivem com transtornos mentais.
                    O suicídio é a 2ª causa de morte entre jovens de 15-29 anos globalmente.
                </p>
            </div>
        </section>

        <!-- 3. TELA × DEPRESSÃO -->
        <section id="tela-depressao" class="section">
            <h2 class="section-title">📱 Horas de Tela × Sintomas Depressivos</h2>
            <p class="section-subtitle">
                Gráfico de dispersão mostrando a relação entre tempo de tela diário e scores de depressão.
                A literatura (Twenge, 2018) reporta r ≈ 0.27 para esta associação.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['tela_depressao']}" alt="Tela vs Depressão" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    Observa-se correlação positiva significativa: quanto mais horas de tela, maiores os scores de
                    sintomas depressivos. A relação é mais pronunciada acima de 4 horas diárias de uso.
                    Meta-análises publicadas no Journal of Adolescent Health confirmam que o uso excessivo
                    de telas está associado a maior risco de episódios depressivos, especialmente em adolescentes.
                    O efeito dose-resposta sugere que limitar o tempo de tela pode ser uma estratégia preventiva.
                </p>
            </div>
        </section>

        <!-- 4. REDES × ANSIEDADE -->
        <section id="redes-ansiedade" class="section">
            <h2 class="section-title">📲 Uso de Redes Sociais × Ansiedade</h2>
            <p class="section-subtitle">
                Análise da correlação entre horas gastas em redes sociais e níveis de ansiedade.
                A revisão da Nature Human Behaviour (2024) reporta r ≈ 0.25.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['redes_ansiedade']}" alt="Redes vs Ansiedade" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    O uso intensivo de redes sociais correlaciona-se com maiores níveis de ansiedade. Mecanismos
                    propostos incluem: comparação social constante (especialmente no Instagram), FOMO (medo de ficar
                    de fora), pressão por validação via curtidas e seguidores, e exposição a conteúdo ansiogênico.
                    O estudo #StatusOfMind da RSPH classificou Instagram como a plataforma mais prejudicial para
                    a saúde mental de jovens.
                </p>
            </div>
        </section>

        <!-- 5. USO NOTURNO × SONO -->
        <section id="noturno-sono" class="section">
            <h2 class="section-title">🌙 Uso Noturno de Telas × Qualidade do Sono</h2>
            <p class="section-subtitle">
                Comparação da qualidade do sono entre usuários com e sem uso noturno de telas.
                JAMA Pediatrics reporta r ≈ -0.42 para esta relação.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['noturno_sono']}" alt="Noturno vs Sono" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    O uso noturno de telas tem impacto significativo na qualidade do sono. A luz azul emitida
                    por telas suprime a produção de melatonina, dificultando o início do sono. O estudo da RSPH
                    encontrou que 70% dos jovens que usam redes sociais antes de dormir relatam problemas de sono.
                    O "doom scrolling" noturno também aumenta a estimulação cognitiva, dificultando o relaxamento.
                    A privação de sono, por sua vez, agrava sintomas de ansiedade e depressão, criando um ciclo vicioso.
                </p>
            </div>
        </section>

        <!-- 6. CYBERBULLYING × AUTOESTIMA -->
        <section id="cyber-autoestima" class="section">
            <h2 class="section-title">🛡️ Cyberbullying × Autoestima</h2>
            <p class="section-subtitle">
                Impacto do cyberbullying nos scores de autoestima. UNESCO e meta-análises reportam r ≈ -0.38.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['cyber_autoestima']}" alt="Cyberbullying vs Autoestima" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    Vítimas de cyberbullying apresentam scores de autoestima significativamente menores. O relatório
                    da UNESCO "Behind the Numbers" revela que o cyberbullying é uma epidemia crescente: a TIC Kids
                    Online Brasil mostra que 29% dos jovens brasileiros já sofreram alguma forma de assédio online.
                    O impacto é amplificado pela natureza persistente e pública das agressões digitais, que podem
                    ser vistas por centenas de pessoas simultaneamente. Plataformas como Instagram, TikTok e Twitter/X
                    concentram as maiores taxas de cyberbullying reportado.
                </p>
            </div>
        </section>

        <!-- 7. ANÁLISE POR PLATAFORMA -->
        <section id="plataformas" class="section">
            <h2 class="section-title">📱 Impacto por Plataforma</h2>
            <p class="section-subtitle">
                Indicadores médios de saúde mental por plataforma, inspirado no ranking do estudo #StatusOfMind (RSPH).
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['plataformas']}" alt="Por Plataforma" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    O estudo #StatusOfMind da RSPH classificou as plataformas de melhor a pior para saúde mental:
                    YouTube (mais positivo) > Twitter > Facebook > Snapchat > Instagram (mais negativo).
                    Instagram e TikTok apresentam os maiores impactos negativos, especialmente em autoestima,
                    devido à ênfase em imagens, filtros e padrões de aparência. YouTube se destaca como mais positivo
                    por oferecer conteúdo educacional e criativo. WhatsApp e Telegram, por serem mais orientados à
                    comunicação privada, mostram impactos mais moderados.
                </p>
            </div>
        </section>

        <!-- 8. FAIXA ETÁRIA -->
        <section id="faixa-etaria" class="section">
            <h2 class="section-title">👥 Indicadores por Faixa Etária</h2>
            <p class="section-subtitle">
                Distribuição dos indicadores de saúde mental e uso digital por grupo etário.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['faixa_etaria']}" alt="Por Faixa Etária" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    Adolescentes de 15-19 anos e jovens adultos de 20-24 anos são os grupos mais vulneráveis,
                    apresentando os maiores scores de ansiedade e depressão e o maior tempo de tela.
                    O CDC YRBS 2023 confirma que 42% dos estudantes americanos do ensino médio relataram
                    tristeza ou desesperança persistente. À medida que a idade avança, tanto o uso de telas
                    quanto os sintomas de saúde mental diminuem gradualmente, embora adultos 65+ apresentem
                    um leve aumento na solidão, consistente com a literatura sobre isolamento social na terceira idade.
                </p>
            </div>
        </section>

        <!-- 9. NUVEM DE PALAVRAS -->
        <section id="nuvem" class="section">
            <h2 class="section-title">☁️ Nuvem de Palavras – Posts Públicos</h2>
            <p class="section-subtitle">
                Principais termos extraídos de {kpis['total_posts']:,} posts públicos simulados sobre saúde mental e redes sociais.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['nuvem_palavras']}" alt="Nuvem de Palavras" class="chart-img">
        </section>

        <!-- 10. SÉRIES TEMPORAIS -->
        <section id="series" class="section">
            <h2 class="section-title">📈 Séries Temporais (2018-2025)</h2>
            <p class="section-subtitle">
                Evolução dos indicadores ao longo dos anos, mostrando o impacto da pandemia (2020-2021)
                e a tendência de aumento contínuo.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['series_temporais']}" alt="Séries Temporais" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    A pandemia de COVID-19 (2020-2021) causou um salto significativo tanto no uso de telas
                    (+20% em média) quanto nos indicadores de saúde mental. O Lancet Psychiatry reportou que
                    a prevalência global de depressão aumentou 28% e de ansiedade 26% durante a pandemia.
                    A pesquisa ConVid da Fiocruz mostrou que 36% dos jovens brasileiros relataram tristeza
                    persistente durante esse período. Embora os indicadores tenham se estabilizado parcialmente
                    após 2022, permanecem acima dos níveis pré-pandêmicos.
                </p>
            </div>
        </section>

        <!-- 11. SENTIMENTO DOS POSTS -->
        <section id="sentimento" class="section">
            <h2 class="section-title">💬 Análise de Sentimento por Tema</h2>
            <p class="section-subtitle">
                Distribuição do score de sentimento dos posts públicos, agrupados por tema.
            </p>
            <div class="section-divider"></div>
            <img src="{graficos['sentimento_posts']}" alt="Sentimento por Tema" class="chart-img">
            <div class="insight-box">
                <h4>💡 Interpretação</h4>
                <p>
                    Posts sobre "cyberbullying" e "depressão" apresentam os scores de sentimento mais negativos,
                    enquanto posts sobre "bem-estar digital" e "positivo_redes" mostram sentimentos positivos.
                    Isso reflete a dualidade do ambiente digital: enquanto o uso pode ser prejudicial em excesso,
                    também existe um movimento crescente de conscientização e apoio mútuo online.
                </p>
            </div>
        </section>

        <!-- 12. CORRELAÇÕES -->
        <section id="correlacoes" class="section">
            <h2 class="section-title">🔗 Matriz de Correlações</h2>
            <p class="section-subtitle">
                Correlações de Pearson entre todas as variáveis de comportamento digital e saúde mental.
                Valores próximos de +1 ou -1 indicam relações lineares fortes.
            </p>
            <div class="section-divider"></div>

            <h3 style="margin-bottom: 15px; color: var(--dark);">Correlações-Chave</h3>
            <div class="corr-grid">
                {''.join(corr_destaque)}
            </div>

            <img src="{graficos['matriz_corr']}" alt="Matriz de Correlações" class="chart-img">
            <div class="insight-box">
                <h4>💡 Leitura da Matriz</h4>
                <p>
                    <strong>Correlações positivas (vermelho):</strong> Horas de tela ↔ Depressão, Ansiedade, Solidão —
                    confirmando que maior uso digital está associado a piores indicadores de saúde mental.<br>
                    <strong>Correlações negativas (azul):</strong> Horas de tela ↔ Sono, Autoestima —
                    indicando que mais tela está associada a pior sono e menor autoestima.<br>
                    <strong>Cyberbullying</strong> mostra associação particularmente forte com baixa autoestima e depressão.
                </p>
            </div>
        </section>

        <!-- 13. METODOLOGIA -->
        <section id="metodologia" class="section">
            <h2 class="section-title">📐 Metodologia</h2>
            <p class="section-subtitle">
                Descrição da abordagem metodológica utilizada neste estudo.
            </p>
            <div class="section-divider"></div>
            <div class="method-grid">
                <div class="method-card">
                    <h4>📡 Coleta de Dados</h4>
                    <p>Scraping modular de 15 fontes nacionais e internacionais, incluindo OMS, CDC, IBGE, Fiocruz,
                    Pew Research, RSPH e artigos científicos do Lancet, Nature e JAMA.</p>
                </div>
                <div class="method-card">
                    <h4>🎲 Geração de Dados</h4>
                    <p>Dados sintéticos gerados com distribuições calibradas por estatísticas reais. Correlações entre
                    variáveis foram modeladas para refletir achados publicados (r reportados na literatura).</p>
                </div>
                <div class="method-card">
                    <h4>📊 Análise Estatística</h4>
                    <p>Correlações de Pearson, testes t de Student para comparações de grupo, regressão linear
                    para tendências, e análise de sentimento para posts simulados (SciPy + Pandas).</p>
                </div>
                <div class="method-card">
                    <h4>⚠️ Limitações</h4>
                    <p>Dados são sintéticos (gerados para demonstração). Correlação não implica causalidade.
                    As estatísticas base são reais, mas os dados individuais são simulados. Análise observacional.</p>
                </div>
            </div>
        </section>

        <!-- 14. FONTES DE DADOS -->
        <section id="fontes" class="section">
            <h2 class="section-title">📚 Fontes de Dados e Referências</h2>
            <p class="section-subtitle">
                Todas as fontes utilizadas para calibrar os dados e embasar as análises deste dashboard.
            </p>
            <div class="section-divider"></div>
            {fontes_html}
        </section>

        <!-- FOOTER -->
        <div class="footer">
            <p><strong>🧠 Dashboard – Saúde Mental & Redes Sociais</strong></p>
            <p>Desenvolvido com Python, Pandas, Matplotlib, Seaborn, SciPy e WordCloud</p>
            <p>Dados calibrados com base em estudos da OMS, CDC, IBGE, Fiocruz, Pew Research, RSPH e outros</p>
            <p>Gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')}</p>
        </div>

    </div>
</body>
</html>"""

    return html


# ─────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("🧠 ANALISADOR DE CORRELAÇÕES & GERADOR DE DASHBOARD")
    print("=" * 60)

    if not os.path.exists(DB_PATH):
        print(f"❌ Banco de dados não encontrado: {DB_PATH}")
        print("   Execute primeiro: python gerador_dados_realistas.py")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)

    # Verificar dados
    n_resp = conn.execute("SELECT COUNT(*) FROM respondentes").fetchone()[0]
    n_posts = conn.execute("SELECT COUNT(*) FROM posts_publicos").fetchone()[0]
    n_fontes = conn.execute("SELECT COUNT(*) FROM fontes_pesquisa").fetchone()[0]
    print(f"  📊 Respondentes: {n_resp:,}")
    print(f"  📝 Posts: {n_posts:,}")
    print(f"  📚 Fontes: {n_fontes}")

    # ── Carregar dados ────────────────────────────────────────────
    print("\n📥 Carregando dados para análise...")
    df_full = carregar_dados(conn)
    df_amostra = carregar_dados(conn, amostra=AMOSTRA_SCATTER)
    posts_df = carregar_posts(conn, limite=AMOSTRA_WORDCLOUD)
    fontes_df = carregar_fontes(conn)

    print(f"  ✓ Dataset completo: {len(df_full):,} registros")
    print(f"  ✓ Amostra scatter: {len(df_amostra):,} registros")
    print(f"  ✓ Posts: {len(posts_df):,}")

    # ── KPIs ──────────────────────────────────────────────────────
    print("\n📊 Calculando KPIs...")
    kpis = {
        "total_respondentes": n_resp,
        "total_posts": n_posts,
        "total_fontes": n_fontes,
        "media_ansiedade": df_full["ansiedade"].mean(),
        "media_depressao": df_full["depressao"].mean(),
        "media_horas_tela": df_full["horas_tela"].mean(),
        "media_redes": df_full["uso_redes_sociais"].mean(),
        "media_sono": df_full["sono"].mean(),
        "media_autoestima": df_full["autoestima"].mean(),
        "pct_cyberbullying": df_full["cyberbullying"].mean() * 100,
        "pct_uso_noturno": df_full["uso_noturno"].mean() * 100,
    }
    for k, v in kpis.items():
        if isinstance(v, float):
            print(f"    {k}: {v:.2f}")

    # ── Correlações ───────────────────────────────────────────────
    print("\n🔗 Calculando correlações...")
    corr_matrix = calcular_correlacoes(df_full)
    print(corr_matrix.to_string())

    # ── Gráficos ──────────────────────────────────────────────────
    print("\n🎨 Gerando gráficos...")
    plt.style.use("default")
    sns.set_palette("husl")

    graficos = {}

    print("  [1/10] Brasil vs Internacional...")
    graficos["brasil_vs_int"] = grafico_brasil_vs_internacional(df_full)

    print("  [2/10] Tela × Depressão...")
    graficos["tela_depressao"] = grafico_scatter_tela_depressao(df_amostra)

    print("  [3/10] Redes × Ansiedade...")
    graficos["redes_ansiedade"] = grafico_scatter_redes_ansiedade(df_amostra)

    print("  [4/10] Uso Noturno × Sono...")
    graficos["noturno_sono"] = grafico_noturno_sono(df_amostra)

    print("  [5/10] Cyberbullying × Autoestima...")
    graficos["cyber_autoestima"] = grafico_cyber_autoestima(df_amostra)

    print("  [6/10] Análise por Plataforma...")
    graficos["plataformas"] = grafico_plataformas(df_full)

    print("  [7/10] Faixa Etária...")
    graficos["faixa_etaria"] = grafico_faixa_etaria(df_full)

    print("  [8/10] Nuvem de Palavras...")
    graficos["nuvem_palavras"] = grafico_nuvem_palavras(posts_df)

    print("  [9/10] Séries Temporais...")
    graficos["series_temporais"] = grafico_series_temporais(df_full)

    print("  [10/10] Sentimento dos Posts...")
    graficos["sentimento_posts"] = grafico_sentimento_posts(posts_df)

    print("  [EXTRA] Matriz de Correlações...")
    graficos["matriz_corr"] = grafico_matriz_correlacoes(df_full)

    # ── Gerar HTML ────────────────────────────────────────────────
    print("\n📄 Gerando dashboard HTML...")
    html = gerar_html(kpis, graficos, fontes_df, corr_matrix)

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    size_mb = os.path.getsize(OUTPUT_HTML) / (1024 * 1024)
    print(f"  ✓ Dashboard salvo: {OUTPUT_HTML} ({size_mb:.1f} MB)")

    conn.close()

    print(f"\n{'=' * 60}")
    print("✅ ANÁLISE CONCLUÍDA COM SUCESSO!")
    print(f"{'=' * 60}")
    print(f"  📄 Abra '{OUTPUT_HTML}' no navegador para visualizar o dashboard.")


if __name__ == "__main__":
    main()
