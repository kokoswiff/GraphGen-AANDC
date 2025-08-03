# geo_utils.py
import requests

def geocode_city(city_name):
    """
    Retourne (latitude, longitude) pour une ville donnée (via Nominatim).
    Lève une exception si la ville n’est pas trouvée.
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': city_name,
        'format': 'json',
        'limit': 1,
        'accept-language': 'fr'
    }
    headers = {'User-Agent': 'GraphGenAANDC/1.0'}
    resp = requests.get(url, params=params, headers=headers, timeout=10)
    results = resp.json()
    if not results:
        raise ValueError(f"Ville/adresse non trouvée : « {city_name} »")
    lat = float(results[0]['lat'])
    lon = float(results[0]['lon'])
    return lat, lon
