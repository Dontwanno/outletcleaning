import requests
import bs4
from pprint import pprint
url = "https://www.marinetraffic.org/ship-owner-manager-ism-data/STENA-SUPERFAST-VIII/9198953/235089436"

req = requests.get(url)
soup = bs4.BeautifulSoup(req.text, "html.parser")
# Search text for content of: <td id="ship-info__ship-manager__name-of-company"><b>STENA LINE LTD</b></td>

# Find all tables with that class
tables = soup.find_all("table", class_="ship-owner-manager-ism-info__table")

ship_data = {}

for table in tables:
    for row in table.find_all("tr"):
        cells = row.find_all(["td", "th"])
        if len(cells) >= 2:
            # Use the first cell as key, second as value
            key = cells[0].get_text(strip=True).replace(":", "")
            value = cells[1].get_text(strip=True)
            ship_data[key] = value

pprint(ship_data)