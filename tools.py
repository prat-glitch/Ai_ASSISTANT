from datetime import datetime
from zoneinfo import ZoneInfo
from zoneinfo import ZoneInfoNotFoundError
import requests

def get_current_time(location: str):
    location = location.strip()
    if not location:
        return "Error: location is required."

    aliases = {
        "seattle": "America/Los_Angeles",
        "washington": "America/New_York",
        "dc": "America/New_York",
        "new york": "America/New_York",
        "los angeles": "America/Los_Angeles",
        "london": "Europe/London",
        "india": "Asia/Kolkata",
    }

    normalized = location.lower().replace("_", " ")
    timezone_name = aliases.get(normalized)

    if timezone_name is None:
        try:
            zone = ZoneInfo(location)
        except (ZoneInfoNotFoundError, ValueError):
            zone = None
        else:
            now = datetime.now(zone)
            return now.isoformat(timespec="seconds")

    if timezone_name is not None:
        try:
            now = datetime.now(ZoneInfo(timezone_name))
            return now.isoformat(timespec="seconds")
        except (ZoneInfoNotFoundError, ValueError):
            pass

    try:
        geocode_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": location, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        geocode_response.raise_for_status()
        results = geocode_response.json().get("results") or []
        if not results:
            return f"Error: could not find location '{location}'."

        place = results[0]
        latitude = place["latitude"]
        longitude = place["longitude"]

        time_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m",
                "timezone": "auto",
            },
            timeout=10,
        )
        time_response.raise_for_status()
        current = time_response.json().get("current") or {}
        local_time = current.get("time")
        if not local_time:
            return f"Error: could not determine the local time for '{location}'."

        place_name = place.get("name", location)
        return f"{place_name}: {local_time}:00"
    except requests.RequestException as exc:
        return f"Error: unable to look up the location or local time: {exc}"
def get_city():
    return "bangalore"
def get_city_weather(city:str):
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.text
TOOLS = [
    {
        "type":"function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current date and time in the format YYYY-MM-DD HH:MM:SS",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "A city or location name, or a valid IANA timezone such as 'America/New_York' or 'Europe/London'."
                    }
                },
                "required": ["location"]
            }
        }
    }, 
    {
        "type":"function",
        "function":{
            "name":"get_city_weather",
            "description":"Get the current weather for a given city.",
            "parameters":{
                "type":"object",
                "properties":{
                    "city":{
                        "type":"string",
                        "description":"The name of the city to get the weather for."
                    }
                },
                "required":["city"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"get_city",
            "description":" return the current city where user live . when the user asks for 'my city','where i live', 'my location without naming the city etc.'",
            "parameters":{
                "type":"object",
                "properties":{}
            }
        }
    }
]
FUNCTION_NAME_TO_FUNCTION_MAP = {
    "get_current_time": get_current_time,
    "get_city_weather": get_city_weather,
    "get_city":get_city
}