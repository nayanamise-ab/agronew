
import requests

url = (
    "https://karnataka.data.gov.in/"
    "catalog/current-daily-price-various-commodities-various-markets-mandi"
)

try:
    response = requests.get(url, timeout=20)

    print("HTTP Status:", response.status_code)
    print("Response URL:", response.url)
    print("Page accessible:", response.ok)
    print("Response preview:")
    print(response.text[:500])

except requests.RequestException as error:
    print("Connection error:", error)
