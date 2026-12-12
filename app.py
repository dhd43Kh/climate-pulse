import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from src.analyzer import load_data, get_annual_stats, get_city_summary, get_world_summary
from src.predictor import predict_temperature

st.set_page_config(
    page_title="ClimatePulse — Как меняется погода в твоем городе",
    page_icon="🌍",
    layout="wide",
)

# Оформление карточек и текста для легкого чтения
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
        font-size: 17px;
        line-height: 1.5;
        color: #1E3A8A;
    }
    [data-testid="stElementToolbar"] {
        display: none;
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

# --- ЛЕВОЕ МЕНЮ (ПРОСТЫЕ ШАГИ) ---
st.sidebar.title("🌍 ClimatePulse")
st.sidebar.write("Проверь, как изменилась погода за последние 55 лет (с 1970 по 2025 год).")
st.sidebar.markdown("---")

st.sidebar.markdown("**1. Выберите страну:**")
countries = ["Все страны"] + sorted(df["country"].unique().tolist())
selected_country = st.sidebar.selectbox("Страна:", countries, label_visibility="collapsed")

st.sidebar.markdown("**2. Выберите город:**")
if selected_country == "Все страны":
    available_cities = sorted(df["city"].unique().tolist())
else:
    available_cities = sorted(df[df["country"] == selected_country]["city"].unique().tolist())

selected_city = st.sidebar.selectbox("Город:", available_cities, label_visibility="collapsed")

st.sidebar.markdown("**3. Какое время года смотрим?**")
selected_season = st.sidebar.radio(
    "Сезон:",
    ["Весь год", "Зима (Дек–Фев)", "Лето (Июн–Авг)"],
    label_visibility="collapsed",
)

annual_df = get_annual_stats(df, selected_city, season=selected_season)
summary = get_city_summary(annual_df)

st.sidebar.markdown("---")
export_df = pd.DataFrame({
    "Год": annual_df["year"],
    "Средняя температура": annual_df["avg_temp"].map(lambda x: f"{x}°"),
    "Отличие от обычной погоды": annual_df["anomaly"].map(lambda x: f"{x:+.2f}°"),
})
csv_export = export_df.to_csv(index=False, sep=";").encode("utf-8-sig")
st.sidebar.download_button(
    label=f"📥 Скачать таблицу по г. {selected_city}",
    data=csv_export,
    file_name=f"pogoda_{selected_city}_{selected_season}.csv",
    mime="text/csv",
    use_container_width=True,
)

with st.sidebar.expander("ℹ️ Откуда эти цифры?"):
    st.write(
        "Мы собрали ежедневные записи о погоде за 55 лет (с 1970 по 2025 год) из открытых мировых метеоархивов "
        "и посчитали, как изменилась средняя температура."
    )

# --- ГЛАВНАЯ СТРАНИЦА ---
st.title(f"🌡️ Погода в г. {selected_city} ({selected_season.lower()})")

# Понятный вывод без сложных слов
change = summary["temp_change"]
if change >= 1.5:
    verdict_text = (
        f"🔥 <b>Стало заметно жарче:</b> за последние 50 лет воздух в г. {selected_city} "
        f"прогрелся на <b>+{change:.2f} °C</b>. Это очень быстрый рост: зимы стали мягче, а лето — жарче."
    )
elif change > 0.3:
    verdict_text = (
        f"📈 <b>Постепенно теплеет:</b> за 50 лет в г. {selected_city} стало теплее на <b>+{change:.2f} °C</b>. "
        f"Теплых и жарких лет сейчас намного больше, чем во времена наших бабушек и дедушек."
    )
else:
    verdict_text = (
        f"⚖️ <b>Погода почти не изменилась:</b> за 50 лет средняя температура в г. {selected_city} "
        f"осталась примерно на том же уровне (<b>{change:+.2f} °C</b>)."
    )

st.markdown(f'<div class="verdict-box">{verdict_text}</div>', unsafe_allow_html=True)

# 4 простые карточки с цифрами
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Обычная температура сейчас",
    f"{summary['current_avg']} °C",
    help="Средняя температура за последние 10 лет (с 2016 по 2025 год).",
)
col2.metric(
    "Насколько стало теплее",
    f"{summary['temp_change']:+.2f} °C",
    delta=f"{summary['temp_change']:+.2f} °C за 50 лет",
    delta_color="inverse",
    help="Насколько градусов сегодня теплее, чем было в 1970-х годах.",
)
col3.metric(
    "Самый жаркий год",
    f"{summary['hottest_year']} год",
    f"В среднем {summary['hottest_temp']} °C",
    delta_color="off",
    help="Год с самой высокой средней температурой с 1970 года.",
)
col4.metric(
    "Самый холодный год",
    f"{summary['coldest_year']} год",
    f"В среднем {summary['coldest_temp']} °C",
    delta_color="off",
    help="Год с самой низкой средней температурой с 1970 года.",
)

st.markdown("<br>", unsafe_allow_html=True)

# 5 вкладок с максимально понятными названиями
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Как менялась погода",
    "🆚 Сравнить города",
    "🔮 Что будет в 2050 году",
    "🗺️ Карта мира и рейтинг",
    "🌱 Как я могу помочь",
])

# --- ВКЛАДКА 1: ИСТОРИЯ ПОГОДЫ ---
with tab1:
    st.subheader("Цветная лента лет (слева — 1970 год, справа — 2025 год)")
    st.write(
        "Каждая полоска — это один год. **Синий цвет** — год был холоднее обычного, "
        "**красный** — теплее. Посмотрите, как справа почти все полоски стали красными. "
        "Наведите мышку на любую полоску, чтобы увидеть точный год и температуру."
    )

    fig_stripes = px.bar(
        annual_df,
        x="year",
        y=[1] * len(annual_df),
        color="anomaly",
        color_continuous_scale="RdBu_r",
        hover_data={"year": True, "avg_temp": True, "anomaly": True},
        labels={"year": "Год", "anomaly": "Отличие от обычной погоды (°C)", "avg_temp": "Средняя температура (°C)"},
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

    st.subheader("Теплые и холодные годы по сравнению с прошлым веком")
    st.caption("Красные столбики вверх — годы теплее обычного. Синие столбики вниз — годы холоднее обычного.")

    fig_anom = px.bar(
        annual_df,
        x="year",
        y="anomaly",
        color="anomaly",
        color_continuous_scale="RdBu_r",
        labels={"year": "Год", "anomaly": "Отличие от обычной погоды (°C)"},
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
    st.subheader(f"Сравнение г. {selected_city} с другими городами")
    st.write("Выберите города в списке ниже, чтобы увидеть, где погода меняется быстрее.")

    all_cities = sorted(df["city"].unique().tolist())
    base_cities = ["Красноярск", "Москва", "Лондон", "Каир"]
    default_compare = [selected_city] + [c for c in base_cities if c in all_cities and c != selected_city][:3]

    compare_cities = st.multiselect(
        "Какие города сравнить:",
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
                "Насколько потеплело по сравнению с прошлым",
                "Обычная температура воздуха (°C)",
            ],
            horizontal=True,
        )
        y_col = "anomaly" if "Насколько" in metric_choice else "avg_temp"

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
        st.info("👆 Нажмите на поле выше и выберите хотя бы один город.")

# --- ВКЛАДКА 3: ПРОГНОЗ НА БУДУЩЕЕ ---
with tab3:
    st.subheader(f"Какой будет погода в г. {selected_city} в будущем?")
    target_year = st.slider(
        "Передвиньте ползунок, чтобы выбрать год:",
        min_value=2030,
        max_value=2070,
        value=2050,
        step=5,
    )
    pred = predict_temperature(annual_df, target_year=target_year)

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Скорость потепления",
        f"{pred['warming_per_decade']:+.2f} °C",
        "каждые 10 лет",
        delta_color="off",
    )
    c2.metric(
        f"Ожидаемая температура в {target_year} г.",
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
                f"🧭 **Чтобы легче представить:** к **{target_year} году** погода в г. **{selected_city}** "
                f"(~{pred['temp_2050']} °C) станет примерно такой же, как сегодня в г. **{twin['city']}** "
                f"({twin['country']}, там сейчас {twin['current_avg']} °C)."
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
        name="Обычные перепады погоды",
    ))

    fig_pred.add_trace(go.Scatter(
        x=annual_df["year"],
        y=annual_df["avg_temp"],
        mode="lines+markers",
        name="Сейчас (1970–2025)",
        line=dict(color="#1f77b4", width=2),
        hovertemplate="%{y:.1f} °C<extra>Сейчас</extra>",
    ))

    fig_pred.add_trace(go.Scatter(
        x=f_df["year"],
        y=f_df["trend_temp"],
        mode="lines",
        name="Прогноз",
        line=dict(color="#d62728", dash="dash", width=3),
        hovertemplate="%{y:.1f} °C<extra>Прогноз</extra>",
    ))

    fig_pred.update_layout(
        xaxis_title="Год",
        yaxis_title="Средняя температура (°C)",
        height=400,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        hoverlabel=dict(namelength=-1),
    )

    st.plotly_chart(fig_pred, use_container_width=True, config={"displayModeBar": False})

    st.markdown(f"### 🛡️ Как подготовить г. {selected_city} к изменению погоды?")
    curr_t = summary["current_avg"]

    if curr_t < 2.0:
        measures = [
            "**Укреплять дороги и дома:** из-за частых оттепелей земля под фундаментами становится мягче.",
            "**Защищать леса от пожаров:** более сухое и жаркое лето повышает риск пожаров и дыма в городе.",
            "**Чистить и обновлять водостоки:** быстрое таяние снега весной может затапливать улицы.",
        ]
    elif curr_t > 22.0:
        measures = [
            "**Сажать больше деревьев в городе:** тень от деревьев снижает жару на улицах на 3–5 °C.",
            "**Открывать прохладные места для отдыха:** питьевые фонтаны и комнаты с кондиционерами помогают людям в жару.",
            "**Беречь воду:** умный полив парков по каплям вместо обычных шлангов экономит тысячи литров воды.",
        ]
    else:
        measures = [
            "**Создавать больше парков и скверов:** зелень освежает воздух летом и защищает от пыли.",
            "**Утеплять дома:** хорошие окна и стены помогают сохранять тепло зимой и прохладу летом.",
            "**Делать удобные автобусы и велодорожки:** чем меньше машин на дорогах, тем чище воздух в городе.",
        ]

    for m in measures:
        st.markdown(f"- {m}")

# --- ВКЛАДКА 4: КАРТА МИРА С ПЕРЕЛЕТОМ К ВЫБРАННОМУ ГОРОДУ И СТРАНЕ ---
with tab4:
    st.subheader("Карта мира: где теплеет быстрее всего?")
    st.write("Чем **больше и краснее** кружок на карте, тем сильнее выросла температура в этом городе за 50 лет.")

    map_col1, map_col2, map_col3 = st.columns([2, 2, 2])
    with map_col1:
        map_countries = ["Все страны"] + sorted(world_df["country"].unique().tolist())
        default_country_idx = map_countries.index(selected_country) if selected_country in map_countries else 0
        map_country = st.selectbox("🔍 Страна на карте:", options=map_countries, index=default_country_idx)

    with map_col2:
        if map_country == "Все страны":
            map_cities_list = sorted(world_df["city"].tolist())
        else:
            map_cities_list = sorted(world_df[world_df["country"] == map_country]["city"].tolist())

        default_city_idx = map_cities_list.index(selected_city) if selected_city in map_cities_list else 0
        map_search_city = st.selectbox("📍 Город на карте:", options=map_cities_list, index=default_city_idx)

    with map_col3:
        map_view_mode = st.radio(
            "Масштаб карты:",
            ["Приблизить к городу", "Показать весь мир"],
            horizontal=True,
        )
        if "map_reset_id" not in st.session_state:
            st.session_state.map_reset_id = 0
        if st.button("🎯 Вернуть камеру на город", key="reset_map_btn", use_container_width=True):
            st.session_state.map_reset_id += 1



    target_row = world_df[world_df["city"] == map_search_city].iloc[0]
    target_lat = float(target_row["lat"])
    target_lon = float(target_row["lon"])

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
            "temp_change": "Стало теплее на (+°C)",
            "country": "Страна",
            "current_avg": "Обычная температура (°C)",
        },
    )

    fig_map.add_trace(go.Scattergeo(
        lat=[target_lat],
        lon=[target_lon],
        mode="markers+text",
        text=[f"📍 {map_search_city}"],
        textposition="top center",
        textfont=dict(size=14, color="#111827", family="Arial Black"),
        marker=dict(
            size=18,
            color="rgba(59, 130, 246, 0.25)",
            line=dict(width=3, color="#2563EB"),
        ),
        name="Выбранный город",
        hoverinfo="skip",
    ))

    if map_view_mode == "Приблизить к городу":
        fig_map.update_geos(
            center=dict(lat=target_lat, lon=target_lon),
            projection_scale=4.0,
            showcountries=True,
            countrycolor="#CBD5E1",
            showland=True,
            landcolor="#F8FAFC",
            showocean=True,
            oceancolor="#EFF6FF",
        )
    else:
        fig_map.update_geos(
            showcountries=True,
            countrycolor="#CBD5E1",
            showland=True,
            landcolor="#F8FAFC",
            showocean=True,
            oceancolor="#EFF6FF",
        )

    fig_map.update_layout(
        height=490,
        margin=dict(l=0, r=0, t=10, b=0),
        showlegend=False,
    )
    st.plotly_chart(
        fig_map,
        use_container_width=True,
        key=f"world_map_{map_search_city}_{map_view_mode}_{st.session_state.map_reset_id}",
        config={"displayModeBar": False},
    )

    st.subheader("🏆 Список городов: где потеплело сильнее всего")
    st.caption("Нажмите на название любого столбца, чтобы отсортировать список.")
    search_query = st.text_input(
        "🔎 Поиск по буквам (введите начало города или страны, например: Крас, Аф, Бра):",
        placeholder="Начните вводить название...",
    )
    display_df = world_df[["city", "country", "current_avg", "temp_change", "hottest_year"]].copy()
    if search_query:
        q = search_query.strip().lower()
        display_df = display_df[
            display_df["city"].str.lower().str.contains(q)
            | display_df["country"].str.lower().str.contains(q)
        ]
    max_change = float(world_df["temp_change"].max())

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "city": st.column_config.TextColumn("Город"),
            "country": st.column_config.TextColumn("Страна"),
            "current_avg": st.column_config.NumberColumn("Обычная температура", format="%.1f °C"),
            "temp_change": st.column_config.ProgressColumn(
                "Насколько потеплело",
                format="+%.2f °C",
                min_value=0,
                max_value=round(max_change + 0.2, 1),
            ),
            "hottest_year": st.column_config.NumberColumn("Самый жаркий год", format="%d"),
        },
    )

# --- ВКЛАДКА 5: ПЕРСОНАЛЬНЫЙ ВКЛАД В РЕШЕНИЕ ---
with tab5:
    st.subheader("🌱 Простые привычки, которые помогают природе")
    st.write(
        "Каждый из нас может уменьшить количество выхлопных газов и вредного дыма, из-за которых нагревается планета. "
        "Отметьте галочками то, что вы готовы делать, и посмотрите на результат:"
    )

    col_a, col_b = st.columns(2)
    with col_a:
        transport = st.checkbox("🚲 Ходить пешком или ездить на велосипеде на короткие расстояния")
        transit = st.checkbox("🚌 Чаще ездить на автобусе или метро вместо личной машины")
        energy = st.checkbox("💡 Поставить энергосберегающие лампы и выключать приборы из розетки")
    with col_b:
        food = st.checkbox("🥗 Есть меньше красного мяса (1–2 раза в неделю вместо каждого дня)")
        recycle = st.checkbox("♻️ Сортировать мусор и реже покупать воду в одноразовом пластике")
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
    m1.metric("Меньше вредных газов за 1 год", f"-{yearly_saved:.2f} тонн")
    m2.metric("Меньше вредных газов за 10 лет", f"-{ten_year_saved:.2f} тонн")
    m3.metric("Это как посадить", f"🌲 {equivalent_trees} деревьев")

    if ten_year_saved > 0:
        st.markdown(f"#### 🏙️ А если так сделают жители г. {selected_city}?")
        participants = st.slider(
            "Сколько человек присоединится к вам:",
            min_value=1000,
            max_value=100000,
            value=10000,
            step=1000,
        )
        city_saved = ten_year_saved * participants
        cars_removed = int(city_saved / 4.6)

        st.success(
            f"Если так поступят **{participants:,} жителей г. {selected_city}**, "
            f"воздух станет чище на **{city_saved:,.0f} тонн вредных газов** за 10 лет — "
            f"словно с улиц города на целый год убрали **{cars_removed:,} машин**!"
        )
# ������� ������ ���������� Streamlit
