"""
Krisha Analytics API — недельный ряд средней цены м² (продажа квартир).

Как устроен API:
- параметр `id` — родительский регион; в ответе приходят ВСЕ его дочерние регионы
  (id=0 → города Казахстана, id=2 → районы Алматы, id=73 → мкр Бостандыкского р-на);
- параметр `geo` сервер игнорирует — нужный регион выбираем фильтром по полю `geo` в ответе.
"""

import requests

import config

ALMATY_GEO = 2

# geo-коды районов Алматы (дочерние регионы id=2)
ALMATY_DISTRICT_GEO = {
    "Алатауский":    3,
    "Алмалинский":   26,
    "Ауэзовский":    29,
    "Бостандыкский": 73,
    "Жетысуский":    83,
    "Медеуский":     89,
    "Турксибский":   99,
    "Наурызбайский": 783,
}

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://krisha.kz/analytics/",
}


# Некэшированный запрос Krisha считает ~10 с (повторный — <1 с), поэтому таймаут с запасом
def fetch_price_series(district: str = "", rooms: int = 0, timeout: int = 30) -> tuple[list[dict], str]:
    """
    Возвращает (ряд точек по возрастанию даты, название региона).

    district — район Алматы ("Бостандыкский"); неизвестный/пустой → весь Алматы.
    rooms    — 1..5, 0 = все квартиры.
    Каждая точка: {"last_updated", "average_kzt", "total", ...}.
    """
    geo = ALMATY_DISTRICT_GEO.get(district)
    parent_id = ALMATY_GEO if geo else 0
    geo = geo or ALMATY_GEO

    resp = requests.get(
        config.KRISHA_ANALYTICS_URL,
        params={"id": parent_id, "rooms": rooms or "", "buildingType": "", "mode": "long"},
        headers=_HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    raw = resp.json()
    if not isinstance(raw, list):
        raise ValueError(f"неожиданный формат ответа: {type(raw).__name__}")

    series = [p for p in raw if p.get("geo") == geo and p.get("average_kzt")]
    if not series:
        raise ValueError(f"нет данных для geo={geo}")
    series.sort(key=lambda p: p.get("last_updated", ""))
    return series, series[-1].get("geo_title", "")
