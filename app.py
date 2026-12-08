import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from src.analyzer import load_data, get_annual_stats, get_city_summary, get_world_summary
from src.predictor import predict_temperature

st.set_page_config(
    page_title="ClimatePulse — Как меняется климат в твоем городе",
    page_icon="🌍",
    layout="wide",
)

# Кастомные стили для карточек и удобного чтения
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }
    div[data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetric"] label {
        font-weight: 600;
        color: #475569;
    }
    button[data-baseweb="tab"] {
        font-size: 16px;
        font-weight: 600;
        padding: 10px 18px;
    }
    .verdict-box {
        background-color: #EFF6FF;
        border-left: 5px solid #3B82F6;
        padding: 16px 20px;
        border-radius: 8px;
        margin-bottom: 20px;
        font-size: 16px;
        color: #1E3A8A;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def get_cached_data():
    return load_data()


df = get_cached_data()
world_df = get_world_summary(df)

# --- БОКОВАЯ ПАНЕЛЬ (ПОШАГОВЫЙ ВЫБОР) ---
st.sidebar.title("🌍 ClimatePulse")
st.sidebar.write("Узнай, как изменился климат за 55 лет (1970–2025)")
st.sidebar.markdown("---")

st.sidebar.markdown("**Шаг 1. Выберите страну**")
countries = ["Все страны"] + sorted(df["country"].unique().tolist())
selected_country = st.sidebar.selectbox("Страна:", countries, label_visibility="collapsed")

st.sidebar.markdown("**Шаг 2. Выберите город**")
if selected_country == "Все страны":
    available_cities = sorted(df["city"].unique().tolist())
else:
    available_cities = sorted(df[df["country"] == selected_country]["city"].unique().tolist())

selected_city = st.sidebar.selectbox("Город:", available_cities, label_visibility="collapsed")

st.sidebar.markdown("**Шаг 3. Какое время года смотрим?**")
selected_season = st.sidebar.radio(
    "Сезон:",
    ["Весь год", "Зима (Дек–Фев)", "Лето (Июн–Авг)"],
    label_visibility="collapsed",
)

annual_df = get_annual_stats(df, selected_city, season=selected_season)
summary = get_city_summary(annual_df)

st.sidebar.markdown("---")
csv_export = annual_df.to_csv(index=False).encode("utf-8-sig")
st.sidebar.download_button(
    label=f"📥 Скачать таблицу данных ({selected_city})",
    data=csv_export,
    file_name=f"climate_{selected_city}_{selected_season}.csv",
    mime="text/csv",
    use_container_width=True,
)

with st.sidebar.expander("ℹ️ Откуда взяты данные?"):
    st.write(
        "Используются реальные архивные метеоданные (ERA5) с 1970 по 2025 год. "
        "Мы сравниваем современную температуру с климатической нормой 1970–2000 годов."
    )

# --- ГЛАВНЫЙ ЭКРАН ---
st.title(f"🌡️ Как меняется климат: {selected_city} ({selected_season.lower()})")

# Понятный вердикт простыми словами
change = summary["temp_change"]
if change >= 1.5:
    verdict_text = (
        f"🔥 <b>Сильное потепление:</b> за последние 50 лет температура в г. {selected_city} "
        f"выросла на <b>+{change:.2f} °C</b>. Это быстрее, чем в среднем по планете — климат заметно меняется."
    )
elif change > 0.3:
    verdict_text = (
        f"📈 <b>Умеренное потепление:</b> за 50 лет в г. {selected_city} стало теплее на <b>+{change:.2f} °C</b>. "
        f"Жаркие годы стали случаться значительно чаще, чем в XX веке."
    )
else:
    verdict_text = (
        f"⚖️ <b>Стабильный климат:</b> за 50 лет средняя температура в г. {selected_city} "
        f"изменилась незначительно (<b>{change:+.2f} °C</b>)."
    )

st.markdown(f'<div class="verdict-box">{verdict_text}</div>', unsafe_allow_html=True)

# Блок ключевых карточек с понятными подписями и подсказками
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Обычная t° сейчас",
    f"{summary['current_avg']} °C",
    help="Средняя температура за последние 10 лет (2016–2025).",
)
col2.metric(
    "На сколько потеплело",
    f"{summary['temp_change']:+.2f} °C",
    delta=f"{summary['temp_change']:+.2f} °C за 50 лет",
    delta_color="inverse",
    help="Разница между температурой 1970-х годов и последних 10 лет.",
)
col3.metric(
    "Самый жаркий год",
    f"{summary['hottest_year']} г.",
    f"В среднем {summary['hottest_temp']} °C",
    delta_color="off",
    help="Год с самой высокой средней температурой за всю историю наблюдений с 1970 года.",
)
col4.metric(
    "Самый холодный год",
    f"{summary['coldest_year']} г.",
    f"В среднем {summary['coldest_temp']} °C",
    delta_color="off",
    help="Год с самой низкой средней температурой за всю историю наблюдений с 1970 года.",
)

st.markdown("<br>", unsafe_allow_html=True)

# 5 вкладок с простыми и понятными названиями
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 История климата",
    "🆚 Сравнить с другими",
    "🔮 Что будет в 2050 году",
    "🗺️ Где теплеет быстрее всего",
    "🌱 Как я могу помочь",
])

# --- ВКЛАДКА 1: ИСТОРИЯ КЛИМАТА ---
with tab1:
    st.subheader("Климатический штрих-код города (1970 → 2025)")
    st.write(
        "Каждая вертикальная полоска — это один год. **Синий цвет** означает, что год был холоднее обычного, "
        "**красный** — теплее. Обратите внимание, как справа почти все полосы становятся красными."
    )

    fig_stripes = px.bar(
        annual_df,
        x="year",
        y=[1] * len(annual_df),
        color="anomaly",
        color_continuous_scale="RdBu_r",
        hover_data={"year": True, "avg_temp": True, "anomaly": True},
        labels={"year": "Год", "anomaly": "Отклонение от нормы (°C)", "avg_temp": "Средняя t° (°C)"},
    )
    fig_stripes.update_coloraxes(showscale=False)
    fig_stripes.update_layout(
        yaxis_visible=False,
        xaxis_title="",
        height=190,
        margin=dict(l=0, r=0, t=10, b=20),
        bargap=0.03,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_stripes, use_container_width=True, config={"displayModeBar": False})

    st.subheader("Насколько каждый год отличался от нормы (1970–2000 гг.)")
    st.caption("Столбцы вверх (красные) — годы теплее нормы. Столбцы вниз (синие) — годы холоднее нормы.")

    fig_anom = px.bar(
        annual_df,
        x="year",
        y="anomaly",
        color="anomaly",
        color_continuous_scale="RdBu_r",
        labels={"year": "Год", "anomaly": "Отклонение (°C)"},
    )
    fig_anom.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=15, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
    )
    st.plotly_chart(fig_anom, use_container_width=True, config={"displayModeBar": False})

# --- ВКЛАДКА 2: СРАВНЕНИЕ ГОРОДОВ ---
with tab2:
    st.subheader(f"Сравнение г. {selected_city} с другими городами мира")
    st.write("Добавьте или удалите города в списке ниже, чтобы сравнить, где климат меняется быстрее.")

    all_cities = sorted(df["city"].unique().tolist())
    base_cities = ["Красноярск", "Москва", "Лондон", "Каир"]
    default_compare = [selected_city] + [c for c in base_cities if c in all_cities and c != selected_city][:3]

    compare_cities = st.multiselect(
        "Города на графике:",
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
            "Что показать на графике:",
            [
                "Скорость потепления (насколько стало теплее относительно нормы)",
                "Реальная температура воздуха (°C)",
            ],
            horizontal=True,
        )
        y_col = "anomaly" if "Скорость" in metric_choice else "avg_temp"

        fig_comp = px.line(
            merged_comp,
            x="year",
            y=y_col,
            color="city",
            markers=True,
            labels={"year": "Год", y_col: "°C", "city": "Город"},
        )
        fig_comp.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            hovermode="x unified",
        )
        st.plotly_chart(fig_comp, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("👆 Выберите хотя бы один город в списке выше, чтобы построить график.")

# --- ВКЛАДКА 3: ПРОГНОЗ НА БУДУЩЕЕ ---
with tab3:
    st.subheader(f"Каким будет климат в г. {selected_city} в будущем?")
    target_year = st.slider(
        "Передвиньте ползунок, чтобы выбрать год прогноза:",
        min_value=2030,
        max_value=2070,
        value=2050,
        step=5,
    )
    pred = predict_temperature(annual_df, target_year=target_year)

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Скорость нагрева",
        f"{pred['warming_per_decade']:+.2f} °C",
        "каждые 10 лет",
        delta_color="off",
    )
    c2.metric(
        f"Ожидаемая t° в {target_year} г.",
        f"{pred['temp_2050']} °C",
        f"сейчас {summary['current_avg']} °C",
        delta_color="off",
    )
    c3.metric(
        f"Станет теплее еще на",
        f"{pred['extra_warming']:+.2f} °C",
        f"к {target_year} году",
        delta_color="off",
    )

    # Поиск климатического близнеца (только для режима "Весь год")
    if selected_season == "Весь год":
        other_cities = world_df[world_df["city"] != selected_city].copy()
        other_cities["diff"] = (other_cities["current_avg"] - pred["temp_2050"]).abs()
        twin = other_cities.sort_values("diff").iloc[0]

        fig_comp = px.line(
            merged_comp,
            x="year",
            y=y_col,
            color="city",
            markers=True,
            labels={"year": "Год", y_col: "°C", "city": "Город"},
        )
        fig_comp.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            hovermode="x unified",
        )
        st.plotly_chart(fig_comp, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("👆 Выберите хотя бы один город в списке выше, чтобы построить график.")

# --- ВКЛАДКА 3: ПРОГНОЗ НА БУДУЩЕЕ ---
with tab3:
    st.subheader(f"Каким будет климат в г. {selected_city} в будущем?")
    target_year = st.slider(
        "Передвиньте ползунок, чтобы выбрать год прогноза:",
        min_value=2030,
        max_value=2070,
        value=2050,
        step=5,
    )
    pred = predict_temperature(annual_df, target_year=target_year)

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Скорость нагрева",
        f"{pred['warming_per_decade']:+.2f} °C",
        "каждые 10 лет",
        delta_color="off",
    )
    c2.metric(
        f"Ожидаемая t° в {target_year} г.",
        f"{pred['temp_2050']} °C",
        f"сейчас {summary['current_avg']} °C",
        delta_color="off",
    )
    c3.metric(
        "Станет теплее еще на",
        f"{pred['extra_warming']:+.2f} °C",
        f"к {target_year} году",
        delta_color="off",
    )

    if selected_season == "Весь год":
        other_cities = world_df[world_df["city"] != selected_city].copy()
        other_cities["diff"] = (other_cities["current_avg"] - pred["temp_2050"]).abs()
        twin = other_cities.sort_values("diff").iloc[0]

        if twin["diff"] <= 2.5:
            st.info(
                f"🧭 **Наглядное сравнение:** к **{target_year} году** среднегодовая температура в г. **{selected_city}** "
                f"(~{pred['temp_2050']} °C) станет примерно такой же, как сегодня в г. **{twin['city']}** "
                f"({twin['country']}, сейчас там {twin['current_avg']} °C)."
            )

    f_df = pred["forecast_df"]
    fig_pred = go.Figure()

    fig_pred.add_trace(go.Scatter(
        x=pd.concat([f_df["year"], f_df["year"][::-1]]),
        y=pd.concat([f_df["upper_bound"], f_df["lower_bound"][::-1]]),
        fill="toself",
        fillcolor="rgba(214, 39, 40, 0.12)",
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip",
        showlegend=True,
        name="Возможные колебания погоды",
    ))

    fig_pred.add_trace(go.Scatter(
        x=annual_df["year"],
        y=annual_df["avg_temp"],
        mode="lines+markers",
        name="Реальная температура (1970–2025)",
        line=dict(color="#1f77b4", width=2),
    ))

    fig_pred.add_trace(go.Scatter(
        x=f_df["year"],
        y=f_df["trend_temp"],
        mode="lines",
        name="Прогноз (линия тренда)",
        line=dict(color="#d62728", dash="dash", width=3),
    ))

    fig_pred.update_layout(
        xaxis_title="Год",
        yaxis_title="Средняя температура (°C)",
        height=400,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    st.plotly_chart(fig_pred, use_container_width=True, config={"displayModeBar": False})

    st.markdown(f"### 🛡️ Что нужно делать г. {selected_city}, чтобы адаптироваться?")
    curr_t = summary["current_avg"]

    if curr_t < 2.0:
        measures = [
            "**Укреплять дороги и фундаменты:** из-за оттепелей и таяния мерзлоты грунт становится нестабильным.",
            "**Защищать леса от пожаров:** более сухое и жаркое лето повышает риск лесных пожаров и смога.",
            "**Обновлять ливневки:** быстрое весеннее таяние снега создает риск подтопления улиц.",
        ]
    elif curr_t > 22.0:
        measures = [
            "**Высаживать больше деревьев и «зеленых крыш»:** тень и растения снижают жару на улицах на 3–5 °C.",
            "**Открывать прохладные зоны отдыха:** питьевые фонтаны и кондиционируемые помещения защищают людей в пик жары.",
            "**Экономить воду:** внедрение умного капельного полива парков и повторного использования воды.",
        ]
    else:
        measures = [
            "**Создавать больше парков и скверов:** зелень охлаждает город летом и очищает воздух.",
            "**Утеплять дома:** современная теплоизоляция экономит энергию на обогрев зимой и кондиционеры летом.",
            "**Развивать удобный общественный транспорт и велодорожки:** меньше машин — чище воздух и меньше выбросов.",
        ]

    for m in measures:
        st.markdown(f"- {m}")

# --- ВКЛАДКА 4: КАРТА МИРА И РЕЙТИНГ ---
with tab4:
    st.subheader("Карта мира: где теплеет быстрее всего?")
    st.write("Чем **больше и краснее** круг на карте, тем сильнее выросла температура в этом городе за 50 лет.")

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
            "current_avg": "Обычная t° сейчас (°C)",
        },
    )
    fig_map.update_layout(height=460, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})

    st.subheader("🏆 Рейтинг городов по скорости потепления")
    st.caption("Нажмите на заголовок любого столбца, чтобы отсортировать таблицу.")
    display_df = world_df[["city", "country", "current_avg", "temp_change", "hottest_year"]].copy()
    max_change = float(display_df["temp_change"].max())

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "city": st.column_config.TextColumn("Город"),
            "country": st.column_config.TextColumn("Страна"),
            "current_avg": st.column_config.NumberColumn("Обычная t° сейчас", format="%.1f °C"),
            "temp_change": st.column_config.ProgressColumn(
                "Рост за 50 лет",
                format="+%.2f °C",
                min_value=0,
                max_value=round(max_change + 0.2, 1),
            ),
            "hottest_year": st.column_config.NumberColumn("Самый жаркий год", format="%d"),
        },
    )

# --- ВКЛАДКА 5: ПЕРСОНАЛЬНЫЙ ВКЛАД В РЕШЕНИЕ ---
with tab5:
    st.subheader("🌱 Калькулятор полезных экопривычек")
    st.write(
        "Даже небольшие изменения в повседневной жизни сокращают выбросы углекислого газа (CO₂). "
        "Отметьте шаги, которые вам подходят, и посмотрите, какой результат это даст:"
    )

    col_a, col_b = st.columns(2)
    with col_a:
        transport = st.checkbox("🚲 Ходить пешком или ездить на велосипеде на короткие расстояния (-0.4 т CO₂/год)")
        transit = st.checkbox("🚌 Чаще выбирать автобус или метро вместо личного авто (-1.1 т CO₂/год)")
        energy = st.checkbox("💡 Использовать LED-лампы и выключать технику из розетки (-0.3 т CO₂/год)")
    with col_b:
        food = st.checkbox("🥗 Есть меньше красного мяса — 1–2 раза в неделю (-0.6 т CO₂/год)")
        recycle = st.checkbox("♻️ Сортировать мусор и реже брать одноразовый пластик (-0.25 т CO₂/год)")
        trees = st.slider("🌳 Сколько деревьев вы готовы посадить за год?", min_value=0, max_value=20, value=2)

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
    m1.metric("Ваш вклад за 1 год", f"-{yearly_saved:.2f} т CO₂")
    m2.metric("Ваш вклад за 10 лет", f"-{ten_year_saved:.2f} т CO₂")
    m3.metric("Это как посадить", f"🌲 {equivalent_trees} деревьев")

    if ten_year_saved > 0:
        st.markdown(f"#### 🏙️ А если нас поддержат жители г. {selected_city}?")
        participants = st.slider(
            "Выберите количество жителей, которые присоединятся:",
            min_value=1000,
            max_value=100000,
            value=10000,
            step=1000,
        )
        city_saved = ten_year_saved * participants
        cars_removed = int(city_saved / 4.6)

        st.success(
            f"Если так сделают **{participants:,} жителей г. {selected_city}**, "
            f"мы сократим выбросы на **{city_saved:,.0f} тонн CO₂** за 10 лет — "
            f"словно с улиц города на целый год убрали **{cars_removed:,} автомобилей**!"
        )
