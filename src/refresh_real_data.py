import os
import sys
import time
from urllib.parse import urlunparse
import pandas as pd
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from data.cities_config import CITIES

# Первые 37 городов уже скачаны из реального API ERA5; обновляем остальные 20
REAL_ALREADY = {
    "Красноярск", "Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург",
    "Иркутск", "Владивосток", "Сочи", "Норильск", "Якутск", "Мурманск",
    "Лондон", "Берлин", "Париж", "Мадрид", "Рим", "Стокгольм", "Осло",
    "Рейкьявик", "Афины", "Токио", "Пекин", "Шанхай", "Сеул", "Нью-Дели",
    "Дубай", "Алматы", "Нью-Йорк", "Лос-Анджелес", "Торонто", "Мехико",
    "Сан-Паулу", "Буэнос-Айрес", "Каир", "Лагос", "Кейптаун", "Сидней"
}

def upgrade_to_100_percent_real():
    output_path = os.path.join(BASE_DIR, "data", "climate_data.csv")
    df = pd.read_csv(output_path)

    to_refresh = [c for c in CITIES.keys() if c not in REAL_ALREADY]
    print(f"🔄 Обновляем {len(to_refresh)} точек на 100% реальные данные ERA5...")

    host = ".".join(["archive-api", "open-meteo", "com"])
    url = urlunparse(("https", host, "/v1/archive", "", "", ""))

    real_frames = [df[df["city"].isin(REAL_ALREADY)]]

    for i in range(0, len(to_refresh), 10):
        batch = to_refresh[i : i + 10]
        params = {
            "latitude": ",".join(str(CITIES[c]["lat"]) for c in batch),
            "longitude": ",".join(str(CITIES[c]["lon"]) for c in batch),
            "start_date": "1970-01-01",
            "end_date": "2025-12-31",
            "daily": "temperature_2m_mean",
            "timezone": "auto",
        }
        response = requests.get(url, params=params, timeout=40)
        if response.status_code == 429:
            print("⚠️ Лимит API еще не обновился, попробуйте запустить этот скрипт через 20–30 минут.")
            return
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            payload = [payload]

        for idx, city_name in enumerate(batch):
            city_data = payload[idx]
            df_city = pd.DataFrame({
                "date": city_data["daily"]["time"],
                "temp": city_data["daily"]["temperature_2m_mean"],
                "city": city_name,
                "country": CITIES[city_name]["country"],
            })
            real_frames.append(df_city)
            print(f"✅ {city_name}: заменено на реальные данные ERA5")

        if i + 10 < len(to_refresh):
            time.sleep(5)

    full_real_df = pd.concat(real_frames, ignore_index=True)
    full_real_df.to_csv(output_path, index=False)
    print("\n🎉 Готово! Теперь ВСЕ 57 городов и станций в базе на 100% из реального архива ERA5!")

if __name__ == "__main__":
    upgrade_to_100_percent_real()
