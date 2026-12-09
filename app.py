
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from io import BytesIO

# ==========================================================
# 1. CONFIGURAÇÃO DA APLICAÇÃO
# ==========================================================

st.set_page_config(
    page_title="E-commerce Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização
st.markdown("""
<style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }

    [data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.15);
        padding: 16px;
        border-radius: 12px;
    }

    h1, h2, h3 {
        font-weight: 650;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# 2. IDENTIDADE VISUAL E TÍTULO
# ==========================================================

st.title("📊 E-commerce Analytics")
st.markdown(
    "Painel de monitoramento e análise de dados de um sistema de e-commerce."
)

st.caption(
    "Indicadores comerciais, desempenho operacional e monitoramento de segurança."
)


# ==========================================================
# 3. CARREGAMENTO DOS DADOS
# ==========================================================

@st.cache_data(show_spinner="Carregando e processando os registros...")
def carregar_dados(conteudo):

    df = pd.read_json(
        BytesIO(conteudo),
        lines=True
    )

    # Conversão de tipos
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True
    )

    colunas_numericas = [
        "status",
        "duration_ms",
        "order_value"
    ]

    for coluna in colunas_numericas:
        df[coluna] = pd.to_numeric(
            df[coluna],
            errors="coerce"
        )

    # Remover registros sem timestamp
    df = df.dropna(subset=["timestamp"])

    # Criar coluna de data
    df["date"] = df["timestamp"].dt.date

    return df


# Localização padrão do arquivo
CAMINHO_ARQUIVO = (
    Path(__file__).parent /
    "data" /
    "ecommerce_ds_b8c824cb7a89.jsonl"
)

st.sidebar.title("📁 Dados")

arquivo_enviado = st.sidebar.file_uploader(
    "Enviar arquivo JSONL",
    type=["jsonl", "json"]
)

try:

    if arquivo_enviado is not None:

        conteudo = arquivo_enviado.getvalue()

    elif CAMINHO_ARQUIVO.exists():

        conteudo = CAMINHO_ARQUIVO.read_bytes()

    else:

        st.info(
            "Envie o arquivo ecommerce_ds_b8c824cb7a89.jsonl "
            "na barra lateral ou coloque-o na pasta data."
        )

        st.stop()

    df = carregar_dados(conteudo)

except Exception as erro:

    st.error(f"Não foi possível carregar os dados: {erro}")
    st.stop()


if df.empty:

    st.warning("O arquivo não possui registros válidos.")
    st.stop()


# ==========================================================
# 4. FILTROS
# ==========================================================

st.sidebar.divider()
st.sidebar.subheader("🔎 Filtros de análise")

data_inicial = df["date"].min()
data_final = df["date"].max()

periodo = st.sidebar.date_input(
    "Período",
    value=(data_inicial, data_final),
    min_value=data_inicial,
    max_value=data_final
)

if isinstance(periodo, (tuple, list)) and len(periodo) == 2:
    inicio, fim = periodo
else:
    inicio = periodo[0] if isinstance(periodo, (tuple, list)) else periodo
    fim = inicio

# Filtros categóricos
paises = sorted(df["country"].dropna().unique())
servicos = sorted(df["service"].dropna().unique())
niveis = sorted(df["level"].dropna().unique())
status_disponiveis = sorted(
    df["status"].dropna().unique().astype(int)
)

pais_filtro = st.sidebar.multiselect(
    "País",
    options=paises,
    default=paises
)

servico_filtro = st.sidebar.multiselect(
    "Serviço",
    options=servicos,
    default=servicos
)

nivel_filtro = st.sidebar.multiselect(
    "Nível do log",
    options=niveis,
    default=niveis
)

status_filtro = st.sidebar.multiselect(
    "Código HTTP",
    options=status_disponiveis,
    default=status_disponiveis
)

# Aplicar filtros
dados = df[
    (df["date"] >= inicio) &
    (df["date"] <= fim) &
    (df["country"].isin(pais_filtro)) &
    (df["service"].isin(servico_filtro)) &
    (df["level"].isin(nivel_filtro)) &
    (df["status"].isin(status_filtro))
].copy()

if dados.empty:

    st.warning(
        "Não foram encontrados registros para os filtros selecionados."
    )

    st.stop()


# ==========================================================
# 5. PREPARAÇÃO DAS MÉTRICAS
# ==========================================================

total_registros = len(dados)

total_erros = (dados["level"] == "ERROR").sum()

total_alertas = (dados["level"] == "WARN").sum()

taxa_erros = (
    total_erros / total_registros * 100
    if total_registros else 0
)

respostas_4xx = (
    (dados["status"] >= 400) &
    (dados["status"] < 500)
).sum()

respostas_5xx = (
    dados["status"] >= 500
).sum()

tempo_medio = dados["duration_ms"].mean()

tempo_p95 = dados["duration_ms"].quantile(0.95)

# Compras concluídas
compras = dados[
    dados["event"] == "purchase_completed"
].copy()

# Evitar duplicação por pedido
pedidos = compras.drop_duplicates(
    subset=["order_id"]
)

total_pedidos = pedidos["order_id"].nunique()

faturamento = pedidos["order_value"].sum()

ticket_medio = (
    faturamento / total_pedidos
    if total_pedidos > 0 else 0
)

# Eventos de segurança
total_bloqueios = (
    dados["event"] == "request_blocked"
).sum()

total_falhas_login = (
    dados["event"] == "authentication_failed"
).sum()

total_rate_limit = (
    dados["event"] == "rate_limit_exceeded"
).sum()


# ==========================================================
# 6. ABAS DO DASHBOARD
# ==========================================================

aba1, aba2, aba3, aba4, aba5 = st.tabs([
    "📈 Visão Geral",
    "💰 Vendas",
    "⚙️ Desempenho",
    "🔐 Segurança",
    "📋 Dados"
])


# ==========================================================
# 7. ABA VISÃO GERAL
# ==========================================================

with aba1:

    st.subheader("Indicadores gerais")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total de registros",
        f"{total_registros:,}".replace(",", ".")
    )

    col2.metric(
        "Faturamento",
        f"R$ {faturamento:,.2f}"
    )

    col3.metric(
        "Pedidos concluídos",
        f"{total_pedidos:,}".replace(",", ".")
    )

    col4.metric(
        "Taxa de logs ERROR",
        f"{taxa_erros:.2f}%"
    )

    col5, col6, col7, col8 = st.columns(4)

    col5.metric("Logs WARN", f"{total_alertas:,}".replace(",", "."))

    col6.metric("Respostas 4xx", f"{respostas_4xx:,}".replace(",", "."))

    col7.metric("Respostas 5xx", f"{respostas_5xx:,}".replace(",", "."))

    col8.metric("Tempo médio", f"{tempo_medio:.2f} ms")

    st.divider()

    # Distribuição dos logs
    st.subheader("Distribuição dos registros")

    col1, col2 = st.columns(2)

    with col1:

        distribuicao = (
            dados["level"]
            .value_counts()
            .rename_axis("Nível")
            .reset_index(name="Quantidade")
        )

        fig = px.pie(
            distribuicao,
            names="Nível",
            values="Quantidade",
            hole=0.55,
            title="Distribuição dos níveis de log"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        paises_dados = (
            dados["country"]
            .value_counts()
            .reset_index()
        )

        paises_dados.columns = [
            "País",
            "Quantidade"
        ]

        fig = px.bar(
            paises_dados.sort_values("Quantidade"),
            x="Quantidade",
            y="País",
            orientation="h",
            title="Registros por país",
            text_auto=True
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    # Volume ao longo do tempo
    st.subheader("Volume de eventos ao longo do tempo")

    dados_tempo = (
        dados.set_index("timestamp")
        .resample("10min")
        .size()
        .reset_index(name="Quantidade")
    )

    fig = px.line(
        dados_tempo,
        x="timestamp",
        y="Quantidade",
        markers=True,
        title="Quantidade de registros a cada 10 minutos"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Eventos mais comuns
    st.subheader("Eventos mais frequentes")

    eventos = (
        dados["event"]
        .value_counts()
        .head(10)
        .reset_index()
    )

    eventos.columns = [
        "Evento",
        "Quantidade"
    ]

    fig = px.bar(
        eventos.sort_values("Quantidade"),
        x="Quantidade",
        y="Evento",
        orientation="h",
        text_auto=True,
        title="Top 10 eventos registrados"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================================
# 8. ABA VENDAS
# ==========================================================

with aba2:

    st.subheader("Análise comercial")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Faturamento total",
        f"R$ {faturamento:,.2f}"
    )

    col2.metric(
        "Pedidos concluídos",
        f"{total_pedidos:,}".replace(",", ".")
    )

    col3.metric(
        "Ticket médio",
        f"R$ {ticket_medio:,.2f}"
    )

    st.caption(
        "O faturamento considera somente purchase_completed "
        "e contabiliza cada order_id uma única vez."
    )

    st.divider()

    if not pedidos.empty:

        # Distribuição dos valores
        st.subheader("Distribuição dos valores dos pedidos")

        fig = px.histogram(
            pedidos,
            x="order_value",
            nbins=30,
            title="Distribuição do valor dos pedidos",
            labels={
                "order_value": "Valor do pedido (R$)"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # Indicadores geográficos
        st.subheader("Desempenho comercial por país")

        vendas_pais = (
            pedidos.groupby("country")
            .agg(
                Pedidos=("order_id", "nunique"),
                Faturamento=("order_value", "sum"),
                Ticket_Medio=("order_value", "mean")
            )
            .reset_index()
        )

        col1, col2 = st.columns(2)

        with col1:

            fig = px.bar(
                vendas_pais,
                x="country",
                y="Pedidos",
                text_auto=True,
                title="Pedidos por país"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            fig = px.bar(
                vendas_pais,
                x="country",
                y="Faturamento",
                text_auto=".2s",
                title="Faturamento por país"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.subheader("Tabela de vendas por país")

        st.dataframe(
            vendas_pais.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Pedidos concluídos")

        st.dataframe(
            pedidos[
                [
                    "timestamp",
                    "order_id",
                    "country",
                    "order_value",
                    "user_id"
                ]
            ].sort_values(
                "timestamp",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "Nenhum pedido concluído foi encontrado "
            "com os filtros selecionados."
        )


# ==========================================================
# 9. ABA DESEMPENHO
# ==========================================================

with aba3:

    st.subheader("Monitoramento dos serviços")

    # Agrupamento por serviço
    desempenho = (
        dados.groupby("service")
        .agg(
            Requisicoes=("service", "count"),
            Tempo_Medio=("duration_ms", "mean"),
            Tempo_Maximo=("duration_ms", "max"),
            Tempo_P95=("duration_ms", lambda x: x.quantile(0.95)),
            Erros_HTTP=("status", lambda x: (x >= 400).sum())
        )
        .reset_index()
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            desempenho.sort_values("Requisicoes"),
            x="Requisicoes",
            y="service",
            orientation="h",
            text_auto=True,
            title="Requisições por serviço"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = px.bar(
            desempenho.sort_values("Tempo_Medio"),
            x="Tempo_Medio",
            y="service",
            orientation="h",
            text_auto=".2f",
            title="Tempo médio de resposta por serviço"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Tabela de desempenho")

    st.dataframe(
        desempenho.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # HTTP
    st.subheader("Distribuição dos códigos HTTP")

    distribuicao_http = (
        dados["status"]
        .value_counts()
        .sort_index()
        .reset_index()
    )

    distribuicao_http.columns = [
        "Código HTTP",
        "Quantidade"
    ]

    fig = px.bar(
        distribuicao_http,
        x="Código HTTP",
        y="Quantidade",
        text_auto=True,
        title="Quantidade de respostas por código HTTP"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Rotas
    st.subheader("Rotas mais acessadas")

    rotas = (
        dados["route"]
        .value_counts()
        .head(15)
        .reset_index()
    )

    rotas.columns = [
        "Rota",
        "Requisições"
    ]

    fig = px.bar(
        rotas.sort_values("Requisições"),
        x="Requisições",
        y="Rota",
        orientation="h",
        text_auto=True,
        title="Top 15 rotas"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Métodos HTTP")

    metodos = (
        dados["method"]
        .value_counts()
        .reset_index()
    )

    metodos.columns = [
        "Método",
        "Quantidade"
    ]

    fig = px.pie(
        metodos,
        names="Método",
        values="Quantidade",
        hole=0.45,
        title="Distribuição dos métodos HTTP"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================================
# 10. ABA SEGURANÇA
# ==========================================================

with aba4:

    st.subheader("Monitoramento de segurança")

    # Eventos específicos
    bloqueios = dados[
        dados["event"] == "request_blocked"
    ]

    falhas_login = dados[
        dados["event"] == "authentication_failed"
    ]

    rate_limit = dados[
        dados["event"] == "rate_limit_exceeded"
    ]

    erros_servidor = dados[
        dados["status"] >= 500
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Requisições bloqueadas",
        len(bloqueios)
    )

    col2.metric(
        "Falhas de autenticação",
        len(falhas_login)
    )

    col3.metric(
        "Rate limit excedido",
        len(rate_limit)
    )

    col4.metric(
        "Respostas HTTP 5xx",
        len(erros_servidor)
    )

    st.divider()

    # Distribuição dos eventos
    st.subheader("Eventos de segurança")

    seguranca = pd.DataFrame({
        "Evento": [
            "Requisições bloqueadas",
            "Falhas de autenticação",
            "Rate limit excedido"
        ],
        "Quantidade": [
            len(bloqueios),
            len(falhas_login),
            len(rate_limit)
        ]
    })

    fig = px.bar(
        seguranca,
        x="Evento",
        y="Quantidade",
        text_auto=True,
        title="Ocorrências relacionadas à segurança"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Possíveis atividades suspeitas
    st.subheader("Possíveis atividades suspeitas")

    suspeitos = dados[
        dados["user_agent"].astype(str).str.contains(
            "sqlmap",
            case=False,
            na=False
        )
        |
        dados["route"].astype(str).str.contains(
            r"\.\./|OR.*1=1|etc/passwd",
            case=False,
            na=False,
            regex=True
        )
    ].copy()

    col1, col2 = st.columns(2)

    col1.metric(
        "Registros com indicadores suspeitos",
        len(suspeitos)
    )

    col2.metric(
        "IPs distintos nesses registros",
        suspeitos["client_ip"].nunique()
    )

    st.caption(
        "Esses indicadores apontam requisições potencialmente suspeitas, "
        "mas não comprovam, isoladamente, um ataque bem-sucedido."
    )

    if not suspeitos.empty:

        st.dataframe(
            suspeitos[
                [
                    "timestamp",
                    "client_ip",
                    "country",
                    "user_agent",
                    "route",
                    "event",
                    "status",
                    "level"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    # Distribuição de logs críticos por país
    st.subheader("Alertas e erros por país")

    criticos = dados[
        dados["level"].isin(["WARN", "ERROR"])
    ]

    criticos_pais = (
        criticos.groupby("country")
        .size()
        .reset_index(name="Ocorrências")
    )

    fig = px.bar(
        criticos_pais,
        x="country",
        y="Ocorrências",
        text_auto=True,
        title="Distribuição de alertas e erros por país"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Eventos críticos
    st.subheader("Registros críticos")

    registros_criticos = dados[
        (dados["level"].isin(["WARN", "ERROR"])) |
        (dados["status"] >= 500)
    ].sort_values(
        "timestamp",
        ascending=False
    )

    st.dataframe(
        registros_criticos[
            [
                "timestamp",
                "level",
                "service",
                "country",
                "event",
                "status",
                "route",
                "duration_ms"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# 11. ABA EXPLORAÇÃO DE DADOS
# ==========================================================

with aba5:

    st.subheader("Exploração dos registros")

    st.write(
        f"Total de registros após filtros: **{len(dados):,}**"
    )

    # Seleção das colunas
    colunas_disponiveis = list(dados.columns)

    colunas_selecionadas = st.multiselect(
        "Selecione as colunas que deseja visualizar",
        options=colunas_disponiveis,
        default=[
            "timestamp",
            "level",
            "service",
            "country",
            "event",
            "status",
            "duration_ms",
            "order_value"
        ]
    )

    if colunas_selecionadas:

        st.dataframe(
            dados[colunas_selecionadas],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("Selecione pelo menos uma coluna.")

    st.divider()

    # Download
    st.subheader("Exportação dos dados")

    csv = dados.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="⬇️ Baixar dados filtrados em CSV",
        data=csv,
        file_name="ecommerce_dados_filtrados.csv",
        mime="text/csv"
    )


# ==========================================================
# 12. RODAPÉ
# ==========================================================

st.divider()

st.caption(
    "E-commerce Analytics Dashboard | "
    "Desenvolvido com Python, Pandas, Streamlit e Plotly."
)

st.caption(
    f"Base analisada: {len(df):,} registros | "
    f"Registros após filtros: {len(dados):,}"
)
