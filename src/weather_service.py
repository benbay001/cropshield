"""
weather_service.py
------------------

Service meteorologique pour CropShield.
Utilise l'API Open-Meteo (gratuite, sans cle API).
Fournit:
- Previsions meteo 7 jours
- Alertes meteo (secheresse, inondation, gel, canicule)
- Conseils agricoles bases sur la meteo
- Geocoding (nom de ville -> coordonnees)
"""

import httpx
from datetime import datetime, timedelta
from typing import Optional

# =============================================================================
# CONFIGURATION
# =============================================================================

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

# Timezones par pays africain (pour Open-Meteo)
AFRICA_TIMEZONES = {
    "RDC": "Africa/Kinshasa",
    "Cote d'Ivoire": "Africa/Abidjan",
    "Senegal": "Africa/Dakar",
    "Mali": "Africa/Bamako",
    "Burkina Faso": "Africa/Ouagadougou",
    "Niger": "Africa/Niamey",
    "Cameroun": "Africa/Douala",
    "Gabon": "Africa/Libreville",
    "Congo": "Africa/Brazzaville",
    "Tchad": "Africa/Ndjamena",
    "Central African Republic": "Africa/Bangui",
    "Guinea": "Africa/Conakry",
    "Benin": "Africa/Porto-Novo",
    "Togo": "Africa/Lome",
    "Ghana": "Africa/Accra",
    "Nigeria": "Africa/Lagos",
    "Kenya": "Africa/Nairobi",
    "Uganda": "Africa/Kampala",
    "Tanzania": "Africa/Dar_es_Salaam",
    "Ethiopia": "Africa/Addis_Ababa",
    "Rwanda": "Africa/Kigali",
    "Burundi": "Africa/Bujumbura",
    "Madagascar": "Indian/Antananarivo",
    "Mozambique": "Africa/Maputo",
    "Zambia": "Africa/Lusaka",
    "Zimbabwe": "Africa/Harare",
    "Malawi": "Africa/Blantyre",
    "Angola": "Africa/Luanda",
}

# Seuils d'alertes meteo pour l'agriculture africaine
ALERT_THRESHOLDS = {
    "secheresse": {
        "description": "Secheresse - Pas de pluie depuis 7+ jours",
        "severity": "high",
        "precip_7days_max": 5.0,
        "temp_min_avg": 25.0,
    },
    "inondation": {
        "description": "Fortes pluies - Risque d'inondation",
        "severity": "critical",
        "precip_daily_max": 50.0,
        "precip_3days_max": 80.0,
    },
    "gel": {
        "description": "Risque de gel",
        "severity": "high",
        "temp_min": 2.0,
    },
    "canicule": {
        "description": "Canicule - Temperatures elevees",
        "severity": "high",
        "temp_max": 40.0,
        "temp_max_3days": 38.0,
    },
    "vent_fort": {
        "description": "Vent fort",
        "severity": "medium",
        "wind_max": 50.0,
    },
    "humidite_elevee": {
        "description": "Humidite elevee - Risque fongique",
        "severity": "medium",
        "humidity_min": 85.0,
    },
}

# Codes meteo WMO -> descriptions et icons
WMO_CODES = {
    0: {"desc": "Ciel degage", "icon": "☀️", "desc_en": "Clear sky"},
    1: {"desc": "Principalement degage", "icon": "🌤️", "desc_en": "Mainly clear"},
    2: {"desc": "Partiellement nuageux", "icon": "⛅", "desc_en": "Partly cloudy"},
    3: {"desc": "Couvert", "icon": "☁️", "desc_en": "Overcast"},
    45: {"desc": "Brouillard", "icon": "🌫️", "desc_en": "Fog"},
    48: {"desc": "Brouillard givrant", "icon": "🌫️", "desc_en": "Depositing rime fog"},
    51: {"desc": "Bruine legere", "icon": "🌦️", "desc_en": "Light drizzle"},
    53: {"desc": "Bruine moderee", "icon": "🌦️", "desc_en": "Moderate drizzle"},
    55: {"desc": "Bruine dense", "icon": "🌧️", "desc_en": "Dense drizzle"},
    61: {"desc": "Pluie legere", "icon": "🌧️", "desc_en": "Slight rain"},
    63: {"desc": "Pluie moderee", "icon": "🌧️", "desc_en": "Moderate rain"},
    65: {"desc": "Pluie forte", "icon": "🌧️", "desc_en": "Heavy rain"},
    71: {"desc": "Neige legere", "icon": "❄️", "desc_en": "Slight snow"},
    73: {"desc": "Neige moderee", "icon": "❄️", "desc_en": "Moderate snow"},
    75: {"desc": "Neige forte", "icon": "❄️", "desc_en": "Heavy snow"},
    80: {"desc": "Averses legere", "icon": "🌦️", "desc_en": "Slight rain showers"},
    81: {"desc": "Averses moderees", "icon": "🌧️", "desc_en": "Moderate rain showers"},
    82: {"desc": "Averses violentes", "icon": "⛈️", "desc_en": "Violent rain showers"},
    95: {"desc": "Orage", "icon": "⛈️", "desc_en": "Thunderstorm"},
    96: {"desc": "Orage avec grele legere", "icon": "⛈️", "desc_en": "Thunderstorm with slight hail"},
    99: {"desc": "Orage avec grele forte", "icon": "⛈️", "desc_en": "Thunderstorm with heavy hail"},
}

# Conseils agricoles par type de meteo
AGRICULTURAL_ADVICE = {
    "pluie_prevue": {
        "fr": "Pluie prevue dans les prochaines 24h. Reporter les traitements chimiques et les interventions sur les cultures.",
        "en": "Rain expected in the next 24h. Postpone chemical treatments and field operations.",
    },
    "pas_de_pluie": {
        "fr": "Pas de pluie prevue. Pensez a irriguer si necessaire.",
        "en": "No rain expected. Consider irrigating if needed.",
    },
    "forte_chaleur": {
        "fr": "Temperatures elevees. Arrosez tôt le matin ou en fin de journee. Protegez les jeunes plants.",
        "en": "High temperatures. Water early morning or late afternoon. Protect young plants.",
    },
    "humidite_elevee": {
        "fr": "Humidite elevee. Surveillez les maladies fongiques (mildiou, oidium). Traitez de maniere preventive.",
        "en": "High humidity. Watch for fungal diseases (downy mildew, powdery mildew). Apply preventive treatment.",
    },
    "bonne_condition": {
        "fr": "Conditions favorables pour les travaux des champs. Profitez-en pour planter ou traiter.",
        "en": "Favorable conditions for field work. Take the opportunity to plant or treat.",
    },
    "vent_fort": {
        "fr": "Vent fort prevu. Evitez les traitements par voie aerienne. Securisez les tuteurs.",
        "en": "Strong wind expected. Avoid aerial spraying. Secure plant supports.",
    },
    "gel": {
        "fr": "Risque de gel ! Protegez les cultures sensibles (tomate, poivron, aubergine).",
        "en": "Frost risk! Protect sensitive crops (tomato, pepper, eggplant).",
    },
}


# =============================================================================
# FONCTIONS PRINCIPALES
# =============================================================================


async def get_forecast(
    latitude: float,
    longitude: float,
    days: int = 7,
    timezone: str = "Africa/Kinshasa",
) -> dict:
    """
    Recupere les previsions meteo 7 jours depuis Open-Meteo.

    Args:
        latitude: Latitude du lieu
        longitude: Longitude du lieu
        days: Nombre de jours de previsions (max 16)
        timezone: Fuseau horaire

    Returns:
        Dict avec les previsions formatees
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": ",".join([
            "temperature_2m_max",
            "temperature_2m_min",
            "apparent_temperature_max",
            "apparent_temperature_min",
            "precipitation_sum",
            "precipitation_probability_max",
            "weather_code",
            "wind_speed_10m_max",
            "wind_gusts_10m_max",
            "wind_direction_10m_dominant",
            "uv_index_max",
        ]),
        "hourly": ",".join([
            "relative_humidity_2m",
            "precipitation",
            "temperature_2m",
        ]),
        "timezone": timezone,
        "forecast_days": min(days, 16),
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(OPEN_METEO_URL, params=params)
        response.raise_for_status()
        data = response.json()

    daily = data.get("daily", {})
    hourly = data.get("hourly", {})

    # Formater les previsions journalieres
    forecast_days = []
    for i in range(len(daily.get("time", []))):
        weather_code = daily["weather_code"][i]
        wmo = WMO_CODES.get(weather_code, {"desc": "Inconnu", "icon": "❓", "desc_en": "Unknown"})

        forecast_days.append({
            "date": daily["time"][i],
            "temp_max": daily["temperature_2m_max"][i],
            "temp_min": daily["temperature_2m_min"][i],
            "apparent_max": daily["apparent_temperature_max"][i],
            "apparent_min": daily["apparent_temperature_min"][i],
            "precipitation": daily["precipitation_sum"][i],
            "precipitation_probability": daily["precipitation_probability_max"][i],
            "weather_code": weather_code,
            "weather_desc": wmo["desc"],
            "weather_desc_en": wmo["desc_en"],
            "weather_icon": wmo["icon"],
            "wind_speed": daily["wind_speed_10m_max"][i],
            "wind_gusts": daily["wind_gusts_10m_max"][i],
            "wind_direction": daily["wind_direction_10m_dominant"][i],
            "uv_index": daily["uv_index_max"][i],
        })

    # Calculer les stats horaires (humidite moyenne par jour)
    hourly_humidity = hourly.get("relative_humidity_2m", [])
    hourly_time = hourly.get("time", [])
    if hourly_humidity and hourly_time:
        for day in forecast_days:
            day_date = day["date"]
            day_humidities = [
                hourly_humidity[j]
                for j in range(len(hourly_time))
                if hourly_time[j].startswith(day_date) and hourly_humidity[j] is not None
            ]
            day["humidity_avg"] = round(sum(day_humidities) / len(day_humidities), 1) if day_humidities else None
    else:
        for day in forecast_days:
            day["humidity_avg"] = None

    return {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast": forecast_days,
        "updated_at": datetime.utcnow().isoformat(),
    }


async def get_weather_alerts(latitude: float, longitude: float) -> list:
    """
    Genere des alertes meteo baseses sur les previsions.

    Args:
        latitude: Latitude
        longitude: Longitude

    Returns:
        Liste d'alertes avec severite
    """
    forecast = await get_forecast(latitude, longitude, days=7)
    days = forecast.get("forecast", [])
    alerts = []

    if not days:
        return alerts

    # Recuperer les donnees
    temps_max = [d["temp_max"] for d in days if d["temp_max"] is not None]
    temps_min = [d["temp_min"] for d in days if d["temp_min"] is not None]
    precip_jour = [d["precipitation"] for d in days if d["precipitation"] is not None]
    humidites = [d["humidity_avg"] for d in days if d.get("humidity_avg") is not None]
    vents = [d["wind_speed"] for d in days if d["wind_speed"] is not None]

    # --- Alerte Secheresse ---
    total_precip_7j = sum(precip_jour)
    if total_precip_7j < ALERT_THRESHOLDS["secheresse"]["precip_7days_max"]:
        alerts.append({
            "type": "secheresse",
            "severity": "high",
            "icon": "🏜️",
            "message_fr": f"Secheresse : seulement {total_precip_7j:.1f}mm de pluie prevus sur 7 jours",
            "message_en": f"Drought: only {total_precip_7j:.1f}mm of rain forecast over 7 days",
        })

    # --- Alerte Inondation ---
    if precip_jour:
        max_daily = max(precip_jour)
        if max_daily >= ALERT_THRESHOLDS["inondation"]["precip_daily_max"]:
            alerts.append({
                "type": "inondation",
                "severity": "critical",
                "icon": "🌊",
                "message_fr": f"Fortes pluies : {max_daily:.1f}mm prevus en un seul jour",
                "message_en": f"Heavy rain: {max_daily:.1f}mm expected in a single day",
            })
        elif len(precip_jour) >= 3:
            precip_3j = sum(precip_jour[:3])
            if precip_3j >= ALERT_THRESHOLDS["inondation"]["precip_3days_max"]:
                alerts.append({
                    "type": "inondation",
                    "severity": "high",
                    "icon": "🌧️",
                    "message_fr": f"Pluies cumulees : {precip_3j:.1f}mm sur 3 jours",
                    "message_en": f"Cumulated rain: {precip_3j:.1f}mm over 3 days",
                })

    # --- Alerte Gel ---
    if temps_min:
        min_temp = min(temps_min)
        if min_temp <= ALERT_THRESHOLDS["gel"]["temp_min"]:
            alerts.append({
                "type": "gel",
                "severity": "high",
                "icon": "🥶",
                "message_fr": f"Risque de gel : temperature minimale {min_temp:.1f}°C",
                "message_en": f"Frost risk: minimum temperature {min_temp:.1f}°C",
            })

    # --- Alerte Canicule ---
    if temps_max:
        max_temp = max(temps_max)
        if max_temp >= ALERT_THRESHOLDS["canicule"]["temp_max"]:
            alerts.append({
                "type": "canicule",
                "severity": "high",
                "icon": "🔥",
                "message_fr": f"Canicule : temperature maximale {max_temp:.1f}°C",
                "message_en": f"Heatwave: maximum temperature {max_temp:.1f}°C",
            })
        elif len(temps_max) >= 3:
            avg_3j = sum(temps_max[:3]) / 3
            if avg_3j >= ALERT_THRESHOLDS["canicule"]["temp_max_3days"]:
                alerts.append({
                    "type": "canicule",
                    "severity": "medium",
                    "icon": "🌡️",
                    "message_fr": f"Chaleur persistante : {avg_3j:.1f}°C en moyenne sur 3 jours",
                    "message_en": f"Persistent heat: {avg_3j:.1f}°C average over 3 days",
                })

    # --- Alerte Vent Fort ---
    if vents:
        max_wind = max(vents)
        if max_wind >= ALERT_THRESHOLDS["vent_fort"]["wind_max"]:
            alerts.append({
                "type": "vent_fort",
                "severity": "medium",
                "icon": "💨",
                "message_fr": f"Vent fort : {max_wind:.0f} km/h prevus",
                "message_en": f"Strong wind: {max_wind:.0f} km/h expected",
            })

    # --- Alerte Humidite Elevee ---
    if humidites:
        max_humidity = max(humidites)
        if max_humidity >= ALERT_THRESHOLDS["humidite_elevee"]["humidity_min"]:
            alerts.append({
                "type": "humidite_elevee",
                "severity": "low",
                "icon": "💧",
                "message_fr": f"Humidite elevee : {max_humidity:.0f}% - Risque de maladies fongiques",
                "message_en": f"High humidity: {max_humidity:.0f}% - Risk of fungal diseases",
            })

    # Trier par severite
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    alerts.sort(key=lambda a: severity_order.get(a["severity"], 99))

    return alerts


async def get_agricultural_weather(
    latitude: float,
    longitude: float,
    crop: str,
    language: str = "fr",
) -> dict:
    """
    Genere des conseils agricoles bases sur la meteo et la culture.

    Args:
        latitude: Latitude
        longitude: Longitude
        crop: Nom de la culture (tomate, mais, etc.)
        language: Langue de sortie (fr/en)

    Returns:
        Dict avec previsions, alertes et conseils
    """
    forecast = await get_forecast(latitude, longitude, days=7)
    alerts = await get_weather_alerts(latitude, longitude)
    days = forecast.get("forecast", [])

    if not days:
        return {
            "forecast": forecast,
            "alerts": alerts,
            "advice": [],
            "irrigation_needed": False,
            "treatment_window": None,
        }

    # Analyser les conditions pour des conseils
    advice = []
    today = days[0] if days else {}
    tomorrow = days[1] if len(days) > 1 else {}

    # Pluie aujourd'hui ou demain
    precip_today = today.get("precipitation", 0) or 0
    precip_tomorrow = tomorrow.get("precipitation", 0) or 0
    precip_prob_tomorrow = tomorrow.get("precipitation_probability", 0) or 0

    if precip_tomorrow > 5 or precip_prob_tomorrow > 60:
        advice.append(AGRICULTURAL_ADVICE["pluie_prevue"][language])
    elif precip_today < 1 and precip_tomorrow < 1:
        advice.append(AGRICULTURAL_ADVICE["pas_de_pluie"][language])

    # Temperature
    temp_max_today = today.get("temp_max", 0) or 0
    if temp_max_today >= 38:
        advice.append(AGRICULTURAL_ADVICE["forte_chaleur"][language])

    # Humidite
    humidity_avg = today.get("humidity_avg", 0) or 0
    if humidity_avg >= 80:
        advice.append(AGRICULTURAL_ADVICE["humidite_elevee"][language])

    # Vent
    wind_max = today.get("wind_speed", 0) or 0
    if wind_max >= 40:
        advice.append(AGRICULTURAL_ADVICE["vent_fort"][language])

    # Gel
    temp_min_today = today.get("temp_min", 10) or 10
    if temp_min_today <= 5:
        advice.append(AGRICULTURAL_ADVICE["gel"][language])

    # Si pas d'alerte specifique
    if not advice:
        advice.append(AGRICULTURAL_ADVICE["bonne_condition"][language])

    # Determiner si l'irrigation est necessaire
    irrigation_needed = precip_today < 2 and precip_tomorrow < 2

    # Fenetre de traitement (pas de pluie)
    treatment_window = None
    for i, day in enumerate(days):
        p = day.get("precipitation", 0) or 0
        prob = day.get("precipitation_probability", 0) or 0
        if p < 2 and prob < 30:
            treatment_window = {
                "date": day["date"],
                "day_name": day["weather_desc"],
            }
            break

    # Contexte pour le diagnostiqueur
    diagnostic_context = _build_diagnostic_context(days, alerts, crop, language)

    return {
        "forecast": forecast,
        "alerts": alerts,
        "advice": advice,
        "irrigation_needed": irrigation_needed,
        "treatment_window": treatment_window,
        "diagnostic_context": diagnostic_context,
        "crop": crop,
        "location": {"latitude": latitude, "longitude": longitude},
    }


async def geocode_location(location_name: str) -> list:
    """
    Convertit un nom de lieu en coordonnees geographiques.

    Args:
        location_name: Nom de la ville/lieu

    Returns:
        Liste de resultats avec nom, pays, latitude, longitude
    """
    params = {
        "name": location_name,
        "count": 5,
        "language": "fr",
        "format": "json",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(GEOCODING_URL, params=params)
        response.raise_for_status()
        data = response.json()

    results = []
    for r in data.get("results", []):
        results.append({
            "name": r.get("name", ""),
            "country": r.get("country", ""),
            "admin1": r.get("admin1", ""),
            "latitude": r.get("latitude"),
            "longitude": r.get("longitude"),
            "timezone": r.get("timezone", "Africa/Kinshasa"),
            "population": r.get("population", 0),
        })

    return results


async def reverse_geocode(latitude: float, longitude: float) -> dict:
    """
    Convertit des coordonnees geographiques en nom de lieu (reverse geocoding).
    Retourne les details complets : pays, province, territoire, ville, quartier.

    Args:
        latitude: Latitude
        longitude: Longitude

    Returns:
        Dict avec tous les details du lieu
    """
    # Utiliser l'API Nominatim (OpenStreetMap) pour le reverse geocoding
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "lat": latitude,
        "lon": longitude,
        "format": "json",
        "accept-language": "fr",
        "addressdetails": 1,
        "zoom": 18,
    }
    headers = {
        "User-Agent": "CropShield/1.0 (agricultural-diagnostic-app)"
    }

    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

    address = data.get("address", {})

    # Extraire tous les niveaux administratifs
    country = address.get("country", "")
    state = address.get("state", "")  # Province / Region
    county = address.get("county", "")  # Territoire / District
    city = address.get("city") or address.get("town") or address.get("village") or address.get("hamlet", "")
    suburb = address.get("suburb") or address.get("neighbourhood", "")
    road = address.get("road", "")

    # Construire le nom court avec les details
    parts = []
    if suburb:
        parts.append(suburb)
    if city:
        parts.append(city)
    if county:
        parts.append(county)
    if state:
        parts.append(state)
    if country:
        parts.append(country)

    short_name = ", ".join(parts) if parts else f"{latitude:.4f}, {longitude:.4f}"

    result = {
        "country": country,
        "province": state,
        "territory": county,
        "city": city,
        "quarter": suburb,
        "street": road,
        "full_address": data.get("display_name", ""),
        "short_name": short_name,
        "latitude": latitude,
        "longitude": longitude,
    }

    return result


def get_timezone_for_country(country: str) -> str:
    """
    Retourne le fuseau horaire pour un pays africain.

    Args:
        country: Nom du pays

    Returns:
        Timezone IANA
    """
    return AFRICA_TIMEZONES.get(country, "Africa/Kinshasa")


# =============================================================================
# FONCTIONS UTILITAIRES
# =============================================================================


def _build_diagnostic_context(
    days: list,
    alerts: list,
    crop: str,
    language: str,
) -> str:
    """
    Construit un contexte meteo pour le diagnostiqueur.

    Args:
        days: Previsions journalieres
        alerts: Alertes meteo
        crop: Culture
        language: Langue

    Returns:
        Texte de contexte pour le prompt du diagnostiqueur
    """
    if not days:
        return "Donnees meteorologiques non disponibles."

    today = days[0]
    lines = []

    if language == "fr":
        lines.append(f"Culture : {crop}")
        lines.append(f"Date : {today.get('date', 'N/A')}")
        lines.append(
            f"Temperature : {today.get('temp_min', '?')}°C - {today.get('temp_max', '?')}°C"
        )
        lines.append(f"Meteo : {today.get('weather_desc', 'N/A')}")
        lines.append(
            f"Pluie : {today.get('precipitation', 0)}mm "
            f"(probabilite {today.get('precipitation_probability', 0)}%)"
        )
        lines.append(f"Vent : {today.get('wind_speed', 0)} km/h")
        lines.append(f"Humidite moyenne : {today.get('humidity_avg', 'N/A')}%")

        if alerts:
            lines.append("\nAlertes en cours :")
            for a in alerts:
                lines.append(f"- {a.get('message_fr', a.get('type', ''))}")

        if len(days) > 1:
            lines.append("\nPrevisions 3 prochains jours :")
            for d in days[1:4]:
                lines.append(
                    f"  {d['date']}: {d['weather_desc']}, "
                    f"{d['temp_min']}-{d['temp_max']}°C, "
                    f"pluie {d['precipitation']}mm"
                )
    else:
        lines.append(f"Crop: {crop}")
        lines.append(f"Date: {today.get('date', 'N/A')}")
        lines.append(
            f"Temperature: {today.get('temp_min', '?')}°C - {today.get('temp_max', '?')}°C"
        )
        lines.append(f"Weather: {today.get('weather_desc_en', 'N/A')}")
        lines.append(
            f"Rain: {today.get('precipitation', 0)}mm "
            f"(probability {today.get('precipitation_probability', 0)}%)"
        )
        lines.append(f"Wind: {today.get('wind_speed', 0)} km/h")
        lines.append(f"Average humidity: {today.get('humidity_avg', 'N/A')}%")

        if alerts:
            lines.append("\nActive alerts:")
            for a in alerts:
                lines.append(f"- {a.get('message_en', a.get('type', ''))}")

        if len(days) > 1:
            lines.append("\nForecast next 3 days:")
            for d in days[1:4]:
                lines.append(
                    f"  {d['date']}: {d['weather_desc_en']}, "
                    f"{d['temp_min']}-{d['temp_max']}°C, "
                    f"rain {d['precipitation']}mm"
                )

    return "\n".join(lines)


def get_wind_direction_name(direction_degrees: float) -> str:
    """
    Convertit des degres en direction du vent (FR).

    Args:
        direction_degrees: Direction en degres (0-360)

    Returns:
        Nom de la direction
    """
    directions = [
        "Nord", "Nord-Nord-Est", "Nord-Est", "Est-Nord-Est",
        "Est", "Est-Sud-Est", "Sud-Est", "Sud-Sud-Est",
        "Sud", "Sud-Sud-Ouest", "Sud-Ouest", "Ouest-Sud-Ouest",
        "Ouest", "Ouest-Nord-Ouest", "Nord-Ouest", "Nord-Nord-Ouest",
    ]
    index = round(direction_degrees / 22.5) % 16
    return directions[index]


def format_uv_index(uv: float) -> dict:
    """
    Formate l'indice UV avec conseil de protection.

    Args:
        uv: Indice UV

    Returns:
        Dict avec niveau et conseil
    """
    if uv is None:
        return {"level": "N/A", "color": "#9ca3af", "advice_fr": "Non disponible", "advice_en": "Not available"}

    if uv <= 2:
        return {"level": "Faible", "color": "#22c55e", "advice_fr": "Pas de protection necessaire", "advice_en": "No protection needed"}
    elif uv <= 5:
        return {"level": "Modere", "color": "#eab308", "advice_fr": "Chapeau recommande", "advice_en": "Hat recommended"}
    elif uv <= 7:
        return {"level": "Eleve", "color": "#f97316", "advice_fr": "Protection necessaire", "advice_en": "Protection needed"}
    elif uv <= 10:
        return {"level": "Tres eleve", "color": "#ef4444", "advice_fr": "Protection obligatoire", "advice_en": "Protection mandatory"}
    else:
        return {"level": "Extreme", "color": "#7c3aed", "advice_fr": "Eviter l'extérieur", "advice_en": "Avoid outdoors"}
