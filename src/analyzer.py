import os
import sys
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from data.cities_config import CITIES

DATA_PATH = os.path.join(BASE_DIR, "data", "climate_data.csv")


from src.data_loader import load_all_cities


def load_data() -> pd.DataFrame:
    """Загружает и подготавливает климатические данные (при необходимости создает базу)."""
    if not os.path.exists(DATA_PATH) or os.path.getsize(DATA_PATH) == 0:
        load_all_cities()

    df = pd.read_csv(DATA_PATH)
    df = df.dropna(subset=["temp"])
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    return df



def get_annual_stats(df: pd.DataFrame, city: str, season: str = "Весь год") -> pd.DataFrame:
    """Считает среднюю температуру и аномалию для выбранного города и сезона."""
    city_df = df[df["city"] == city].copy()

    if season == "Зима (Дек–Фев)":
        city_df = city_df[city_df["month"].isin([12, 1, 2])]
    elif season == "Лето (Июн–Авг)":
        city_df = city_df[city_df["month"].isin([6, 7, 8])]

    annual = (
        city_df.groupby("year", as_index=False)["temp"]
        .mean()
        .rename(columns={"temp": "avg_temp"})
    )
    annual["avg_temp"] = annual["avg_temp"].round(2)

    # Базовая норма (1970–2000 гг.) для расчета температурной аномалии
    baseline = annual[(annual["year"] >= 1970) & (annual["year"] <= 2000)]["avg_temp"].mean()
    annual["anomaly"] = (annual["avg_temp"] - baseline).round(2)
    return annual


def get_city_summary(annual_df: pd.DataFrame) -> dict:
    """Возвращает ключевые метрики для KPI-карточек в интерфейсе."""
    first_decade = annual_df.head(10)["avg_temp"].mean()
    last_decade = annual_df.tail(10)["avg_temp"].mean()
    temp_change = round(last_decade - first_decade, 2)

    hottest_row = annual_df.loc[annual_df["avg_temp"].idxmax()]
    coldest_row = annual_df.loc[annual_df["avg_temp"].idxmin()]

    return {
        "current_avg": round(last_decade, 1),
        "temp_change": temp_change,
        "hottest_year": int(hottest_row["year"]),
        "hottest_temp": round(hottest_row["avg_temp"], 1),
        "coldest_year": int(coldest_row["year"]),
        "coldest_temp": round(coldest_row["avg_temp"], 1),
    }


def get_world_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Формирует сводную таблицу по всем городам для карты мира и рейтинга."""
    rows = []
    for city_name, info in CITIES.items():
        if city_name not in df["city"].values:
            continue
        ann = get_annual_stats(df, city_name, season="Весь год")
        summ = get_city_summary(ann)
        rows.append({
            "city": city_name,
            "country": info["country"],
            "lat": info["lat"],
            "lon": info["lon"],
            "current_avg": summ["current_avg"],
            "temp_change": summ["temp_change"],
            "hottest_year": summ["hottest_year"],
            "size_metric": max(summ["temp_change"], 0.2),
        })
    return pd.DataFrame(rows).sort_values(by="temp_change", ascending=False)


if __name__ == "__main__":
    data = load_data()
    krs_annual = get_annual_stats(data, "Красноярск")
    print("Статистика по Красноярску:", get_city_summary(krs_annual))

# ������ ��������� � ML-��������
