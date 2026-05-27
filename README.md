<div align="center">

# 🧠 PsiDB

### Saúde Mental & Redes Sociais — Plataforma de Análise de Dados

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![SQLite](https://img.shields.io/badge/SQLite-500MB%2B-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![pandas](https://img.shields.io/badge/pandas-2.0%2B-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![scipy](https://img.shields.io/badge/scipy-1.10%2B-8CAAE6?style=for-the-badge&logo=scipy&logoColor=white)](https://scipy.org)
[![License](https://img.shields.io/badge/Licença-MIT-00B894?style=for-the-badge)](LICENSE)

**Pipeline completo de ciência de dados** para investigar as correlações entre tempo de tela, uso de redes sociais e indicadores de saúde mental em adolescentes e jovens adultos.

[Visão Geral](#-visão-geral) · [Funcionalidades](#-funcionalidades) · [Arquitetura](#-arquitetura) · [Instalação](#-instalação) · [Como Usar](#-como-usar) · [Dashboard](#-dashboard) · [Dados & Fontes](#-dados--fontes)

</div>

---

## 📌 Visão Geral

O **PsiDB** é uma plataforma de ciência de dados que combina **web scraping**, **geração de dados realistas** e **análise estatística avançada** para mapear o impacto do comportamento digital na saúde mental de jovens no Brasil e no mundo.

O projeto cobre dados de **15 fontes científicas e governamentais** (OMS, CDC, APA, IBGE, Fiocruz, entre outras) e produz um **dashboard HTML interativo** com 10 seções de visualizações, correlações e tendências temporais.

> **Contexto:** Entre 2012 e 2023, os casos de depressão em adolescentes aumentaram **60%** e o uso de redes sociais cresceu **120%** — o PsiDB foi criado para investigar essa relação de forma rigorosa e visual.

---

## ✨ Funcionalidades

| Módulo | Descrição |
|---|---|
| 🌐 **Scraper** | Coleta automática de estatísticas em 15 fontes nacionais e internacionais |
| 🗃️ **Gerador** | Cria ~2 milhões de registros sintéticos calibrados por estudos publicados |
| 📊 **Analisador** | Calcula correlações, gera gráficos e exporta o dashboard HTML completo |
| 🖥️ **Dashboard** | Painel interativo com KPIs, scatter plots, séries temporais e nuvem de palavras |

---

## 🏗️ Arquitetura

```
PsiDB/
├── scraper_saude_mental.py      # Web scraping de 15 fontes científicas
├── gerador_dados_realistas.py   # Geração de 2M+ registros no SQLite
├── analisador_correlacoes.py    # Análise estatística e geração do dashboard
├── dados_estatisticos.json      # Estatísticas de referência da literatura
├── index.html                   # Dashboard HTML gerado automaticamente
└── requirements.txt             # Dependências Python
```

### Fluxo do Pipeline

```mermaid
flowchart LR
    A[🌐 Scraper\nFontes científicas] -->|fontes_pesquisa| B[(saude_mental.db\nSQLite ~500 MB)]
    C[🗃️ Gerador\n2M respondentes\n500K posts] --> B
    B --> D[📊 Analisador\nCorrelações & Gráficos]
    D --> E[🖥️ index.html\nDashboard Interativo]
```

### Tabelas do Banco de Dados

| Tabela | Registros | Descrição |
|---|---|---|
| `respondentes` | ~2.000.000 | Perfil demográfico (idade, sexo, país, estado) |
| `comportamento_digital` | ~2.000.000 | Horas de tela, uso de redes, uso noturno |
| `saude_mental` | ~2.000.000 | Depressão, ansiedade, autoestima, qualidade do sono |
| `posts_publicos` | ~500.000 | Textos para análise de nuvem de palavras |
| `fontes_pesquisa` | 15 | Metadados das fontes científicas coletadas |

---

## 📦 Instalação

**Pré-requisitos:** Python 3.10+

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/psidb.git
cd psidb

# 2. Crie e ative o ambiente virtual
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt
```

---

## 🚀 Como Usar

Execute os módulos na ordem abaixo:

### 1️⃣ Coletar dados das fontes científicas

```bash
python scraper_saude_mental.py
```

> Acessa as 15 fontes, extrai estatísticas e popula a tabela `fontes_pesquisa` no banco SQLite.

### 2️⃣ Gerar base de dados realista

```bash
python gerador_dados_realistas.py
```

> Gera ~2 milhões de respondentes com comportamentos e indicadores de saúde mental calibrados com base em estudos do CDC, IBGE, Pew Research, entre outros. O banco final ocupa **~500 MB**.
>
> ⚠️ A geração pode levar alguns minutos dependendo do hardware.

### 3️⃣ Executar a análise e gerar o dashboard

```bash
python analisador_correlacoes.py
```

> Calcula todas as correlações estatísticas, gera os gráficos e exporta o `index.html` completo.

### 4️⃣ Abrir o dashboard

Abra o arquivo `index.html` em qualquer navegador moderno.

---

## 🖥️ Dashboard

O painel gerado em `index.html` contém **10 seções**:

| # | Seção | Conteúdo |
|---|---|---|
| 1 | **Visão Geral** | KPIs nacionais e internacionais |
| 2 | **Tela × Depressão** | Gráfico de dispersão (r = 0,27) |
| 3 | **Redes Sociais × Ansiedade** | Correlação por plataforma (r = 0,25) |
| 4 | **Uso Noturno × Sono** | Impacto do uso noturno (r = −0,42) |
| 5 | **Cyberbullying × Autoestima** | Correlação negativa (r = −0,38) |
| 6 | **Nuvem de Palavras** | Análise textual dos posts públicos |
| 7 | **Séries Temporais** | Tendências 2012–2023 |
| 8 | **Análise por Plataforma** | Ranking RSPH de impacto na saúde |
| 9 | **Matriz de Correlações** | Heatmap completo das variáveis |
| 10 | **Fontes** | Referências e metadados das fontes |

---

## 📊 Dados & Fontes

Os dados de referência (`dados_estatisticos.json`) e os dados gerados são calibrados com base em:

### 🌍 Fontes Internacionais
- **OMS (WHO)** — Mental Health Fact Sheets 2024
- **CDC** — Youth Risk Behavior Survey (YRBS) 2023
- **APA** — Stress in America Report
- **RSPH** — #StatusOfMind (ranking de plataformas)
- **Common Sense Media** — The Common Sense Census 2021
- **Pew Research Center** — Teens, Social Media & Technology 2024
- **UNICEF** — State of the World's Children 2021
- **UNESCO** — Behind the Numbers: Ending School Violence and Bullying
- **The Lancet** — Digital technology and adolescent mental health
- **JAMA Pediatrics** — Screen Time studies
- **Nature Human Behaviour** — Social media and well-being

### 🇧🇷 Fontes Nacionais
- **Ministério da Saúde** — Dados sobre saúde mental no Brasil
- **IBGE / PNS** — Pesquisa Nacional de Saúde 2019
- **Fiocruz** — ConVid Pesquisa de Comportamentos
- **TIC Kids Online Brasil** — 2024

### 📈 Principais Correlações da Literatura

| Variável A | Variável B | Correlação (r) |
|---|---|---|
| Tempo de tela | Sintomas depressivos | +0,27 |
| Uso de redes sociais | Ansiedade | +0,25 |
| Uso noturno | Qualidade do sono | −0,42 |
| Cyberbullying | Autoestima | −0,38 |
| Redes sociais | Solidão | +0,20 |

---

## 🛠️ Stack Tecnológica

| Categoria | Tecnologias |
|---|---|
| **Linguagem** | Python 3.10+ |
| **Banco de Dados** | SQLite |
| **Análise de Dados** | pandas, numpy, scipy |
| **Visualização** | matplotlib, seaborn |
| **Scraping** | requests, BeautifulSoup4 |
| **Geração de Dados** | Faker, numpy distributions |
| **NLP** | wordcloud |
| **Frontend** | HTML5, CSS3 (Inter font, gradients) |

---

## 📄 Licença

Distribuído sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

---

<div align="center">

Desenvolvido com 💜 para fins de pesquisa em saúde mental digital

**Projeto Saúde Mental & Redes Sociais · Maio 2026**

</div>
