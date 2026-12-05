import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from src.analyzer import load_data, get_annual_stats, get_city_summary, get_world_summary
from src.predictor import predict_temperature

st.set_page_config(
    page_title="ClimatePulse — Мониторинг глобального потепления",
    page_icon="🌍",
    layout="wide",
)


@st.cache_data
def get_cached_data():
    return load_data()


df = get_cached_data()

# Боковая панель (навигация и фильтры)
st.sidebar.title("🌍 ClimatePulse")
st.sidebar.caption("Аналитика климатических изменений (1970–2025)")

countries = ["Все страны"] + sorted(df["country"].unique().tolist())
selected_country = st.sidebar.selectbox("Выберите страну:", countries)

if selected_country == "Все страны":
    available_cities = sorted(df["city"].unique().tolist())
else:
    available_cities = sorted(df[df["country"] == selected_country]["city"].unique().tolist())

selected_city = st.sidebar.selectbox("Выберите город:", available_cities)

selected_season = st.sidebar.radio(
    "Период анализа:",
    ["Весь год", "Зима (Дек–Фев)", "Лето (Июн–Авг)"],
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Зачем это нужно?**\n\n"
    "Глобальное потепление часто кажется абстрактной цифрой. "
    "Этот дашборд показывает на реальных исторических данных, "
    "как меняется температура в конкретных городах и что нас ждет к 2050 году."
)

# Заголовок главной страницы
st.title(f"🌡️ Климатический профиль: {selected_city} ({selected_season})")

annual_df = get_annual_stats(df, selected_city, season=selected_season)
summary = get_city_summary(annual_df)

# Блок ключевых метрик (KPI)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Средняя t° (последние 10 лет)", f"{summary['current_avg']} °C")
col2.metric(
    "Рост за 50 лет",
    f"{summary['temp_change']:+.2f} °C",
    delta=f"{summary['temp_change']:+.2f} °C",
    delta_color="inverse",
)
col3.metric("Самый жаркий год", f"{summary['hottest_year']}", f"{summary['hottest_temp']} °C")
col4.metric("Самый холодный год", f"{summary['coldest_year']}", f"{summary['coldest_temp']} °C")

st.markdown("---")

# 5 вкладок дашборда
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Аномалии и Warming Stripes",
    "🆚 Сравнение городов",
    "🔮 AI-прогноз до 2050 года",
    "🗺️ Карта мира и рейтинг",
    "🌱 Твой вклад в решение",
])

# --- ВКЛАДКА 1: ОБЗОР И ТЕПЛОВЫЕ ПОЛОСЫ ---
with tab1:
    st.subheader("Тепловые полосы (Warming Stripes)")
    st.caption("Каждый столбец — один год (1970–2025). Синий — холоднее нормы, красный — теплее.")

    fig_stripes = px.bar(
        annual_df,
        x="year",
        y=[1] * len(annual_df),
        color="anomaly",
        color_continuous_scale="RdBu_r",
        hover_data={"year": True, "avg_temp": True, "anomaly": True},
        labels={"year": "Год", "anomaly": "Отклонение от нормы (°C)", "avg_temp": "Средняя t° (°C)"},
    )
    fig_stripes.update_layout(
        yaxis_visible=False,
        xaxis_title="",
        height=220,
        margin=dict(l=10, r=10, t=10, b=20),
        bargap=0.05,
    )
    st.plotly_chart(fig_stripes, width="stretch")

    st.subheader("График температурных аномалий (отклонение от нормы 1970–2000 гг.)")
    fig_anom = px.bar(
        annual_df,
        x="year",
        y="anomaly",
        color="anomaly",
        color_continuous_scale="RdBu_r",
        labels={"year": "Год", "anomaly": "Аномалия (°C)"},
    )
    fig_anom.update_layout(height=350)
    st.plotly_chart(fig_anom, width="stretch")

# --- ВКЛАДКА 2: СРАВНЕНИЕ ГОРОДОВ ---
with tab2:
    st.subheader(f"Сравнение динамики потепления между городами ({selected_season})")
    all_cities = sorted(df["city"].unique().tolist())
    default_compare = [c for c in ["Красноярск", "Москва", "Лондон", "Каир"] if c in all_cities]
    compare_cities = st.multiselect(
        "Выберите города для сравнения:",
        options=all_cities,
        default=default_compare,
    )

    if compare_cities:
        comp_frames = []
        for c in compare_cities:
            c_df = get_annual_stats(df, c, season=selected_season)
            c_df["city"] = c
            comp_frames.append(c_df)
        merged_comp = pd.concat(comp_frames, ignore_index=True)

        metric_choice = st.radio(
            "Что сравниваем:",
            ["Температурная аномалия (скорость потепления)", "Абсолютная средняя температура (°C)"],
            horizontal=True,
        )
        y_col = "anomaly" if "Аномалия" in metric_choice else "avg_temp"

        fig_comp = px.line(
            merged_comp,
            x="year",
            y=y_col,
            color="city",
            markers=True,
            labels={"year": "Год", y_col: "°C", "city": "Город"},
        )
        fig_comp.update_layout(height=420)
        st.plotly_chart(fig_comp, width="stretch")
    else:
        st.warning("Выберите хотя бы один город для отображения графика.")

# --- ВКЛАДКА 3: AI-ПРОГНОЗ ---
with tab3:
    st.subheader(f"Прогноз изменения температуры для г. {selected_city} ({selected_season})")
    target_year = st.slider("Горизонт прогноза (год):", min_value=2030, max_value=2070, value=2050, step=5)
    pred = predict_temperature(annual_df, target_year=target_year)

    c1, c2 = st.columns(2)
    c1.metric("Темп потепления", f"{pred['warming_per_decade']:+.2f} °C / 10 лет")
    c2.metric(f"Прогнозируемая средняя t° в {target_year} г.", f"{pred['temp_2050']} °C")

    fig_pred = go.Figure()
    fig_pred.add_trace(go.Scatter(
        x=annual_df["year"],
        y=annual_df["avg_temp"],
        mode="lines+markers",
        name="Исторические данные",
        line=dict(color="#1f77b4"),
    ))
    fig_pred.add_trace(go.Scatter(
        x=pred["forecast_df"]["year"],
        y=pred["forecast_df"]["trend_temp"],
        mode="lines",
        name="Линейный ML-тренд и прогноз",
        line=dict(color="#d62728", dash="dash", width=3),
    ))
    fig_pred.update_layout(
        xaxis_title="Год",
        yaxis_title="Средняя температура (°C)",
        height=420,
    )
    st.plotly_chart(fig_pred, width="stretch")

    if pred["warming_per_decade"] > 0:
        st.error(
            f"⚠️ **Вывод модели:** при сохранении текущего тренда средняя температура в г. {selected_city} "
            f"растет на **{pred['warming_per_decade']} °C каждые 10 лет**. "
            f"К {target_year} году она может достичь **{pred['temp_2050']} °C**, что усилит риски "
            f"аномальной жары, засух и деградации экосистем."
        )

# --- ВКЛАДКА 4: КАРТА МИРА И РЕЙТИНГ ---
with tab4:
    st.subheader("Глобальная карта скорости потепления (1970–2025)")
    st.caption("Размер и цвет круга показывают, насколько градусов выросла среднегодовая температура за 50 лет.")

    world_df = get_world_summary(df)

    fig_map = px.scatter_geo(
        world_df,
        lat="lat",
        lon="lon",
        color="temp_change",
        size="size_metric",
        hover_name="city",
        hover_data={
            "country": True,
            "current_avg": True,
            "temp_change": True,
            "lat": False,
            "lon": False,
            "size_metric": False,
        },
        color_continuous_scale="YlOrRd",
        projection="natural earth",
        labels={
            "temp_change": "Рост t° (+°C)",
            "country": "Страна",
            "current_avg": "Текущая средняя t° (°C)",
        },
    )
    fig_map.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_map, width="stretch")

    st.subheader("🏆 Антирейтинг: где потепление идет быстрее всего")
    st.dataframe(
        world_df[["city", "country", "current_avg", "temp_change", "hottest_year"]].rename(columns={
            "city": "Город",
            "country": "Страна",
            "current_avg": "Средняя t° (последние 10 лет), °C",
            "temp_change": "Рост за 50 лет, °C",
            "hottest_year": "Рекордный год",
        }),
        width="stretch",
        hide_index=True,
    )

# --- ВКЛАДКА 5: ПЕРСОНАЛЬНЫЙ ВКЛАД В РЕШЕНИЕ ---
with tab5:
    st.subheader("🌱 Как твои привычки замедляют глобальное потепление")
    st.write(
        "Каждый человек может снизить выбросы парниковых газов. "
        "Отметь действия, которые ты готов внедрить, и посмотри на эффект за 10 лет:"
    )

    col_a, col_b = st.columns(2)
    with col_a:
        transport = st.checkbox("🚲 Заменить поездки на авто (<5 км) на велосипед или пешие прогулки (-0.4 т CO₂/год)")
        transit = st.checkbox("🚌 Пересесть с личного авто на общественный транспорт (-1.1 т CO₂/год)")
        energy = st.checkbox("💡 Перейти на LED-освещение и выключать приборы из розетки (-0.3 т CO₂/год)")
    with col_b:
        food = st.checkbox("🥗 Сократить потребление красного мяса до 1–2 раз в неделю (-0.6 т CO₂/год)")
        recycle = st.checkbox("♻️ Сортировать отходы и отказаться от одноразового пластика (-0.25 т CO₂/год)")
        trees = st.slider("🌳 Посадить деревьев в год:", min_value=0, max_value=20, value=2)

    yearly_saved = (
        (0.4 if transport else 0)
        + (1.1 if transit else 0)
        + (0.3 if energy else 0)
        + (0.6 if food else 0)
        + (0.25 if recycle else 0)
        + (trees * 0.022)
    )
    ten_year_saved = round(yearly_saved * 10, 2)
    equivalent_trees = int(ten_year_saved / 0.022)

    st.markdown("---")
    m1, m2, m3 = st.columns(3)
    m1.metric("Экономия за 1 год", f"{yearly_saved:.2f} т CO₂")
    m2.metric("Экономия за 10 лет", f"{ten_year_saved:.2f} т CO₂")
    m3.metric("Эквивалент посаженных деревьев", f"🌲 {equivalent_trees} шт.")

    if ten_year_saved > 0:
        st.success(
            f"Если так поступят хотя бы **10 000 жителей г. {selected_city}**, "
            f"город предотвратит выброс **{ten_year_saved * 10000:,.0f} тонн CO₂** за 10 лет!"
        )
