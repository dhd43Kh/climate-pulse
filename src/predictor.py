import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def predict_temperature(annual_df: pd.DataFrame, target_year: int = 2050) -> dict:
    """Строит линейный тренд и прогнозирует температуру до target_year."""
    X = annual_df[["year"]].values
    y = annual_df["avg_temp"].values

    model = LinearRegression()
    model.fit(X, y)

    # Темп потепления за 10 лет (градусов за десятилетие)
    warming_per_decade = round(float(model.coef_[0]) * 10, 2)

    # Строим линию тренда и прогноз на будущее
    min_year = int(annual_df["year"].min())
    future_years = np.arange(min_year, target_year + 1).reshape(-1, 1)
    predicted_temps = model.predict(future_years)

    forecast_df = pd.DataFrame({
        "year": future_years.flatten(),
        "trend_temp": np.round(predicted_temps, 2),
    })

    temp_2050 = round(float(model.predict([[target_year]])[0]), 1)

    return {
        "forecast_df": forecast_df,
        "warming_per_decade": warming_per_decade,
        "temp_2050": temp_2050,
    }
