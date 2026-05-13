import argparse
import json
import os
from pprint import pprint
from time import time, perf_counter
from typing import Any
from urllib.parse import unquote

import bs4
from curl_cffi import requests


AUTOCOMPLETE_URL = "https://www.marinetraffic.org/search-main-autocomplete/vessels"
BASE_URL = "https://www.marinetraffic.org"
DEFAULT_IMO = "9198953"


def try_generate_cf_clearance_with_playwright(referer: str) -> str:
	"""Open a browser and try to capture cf_clearance after Cloudflare checks.

	Set MT_GENERATE_CF_CLEARANCE=1 to enable this flow.
	"""
	try:
		from playwright.sync_api import sync_playwright
	except Exception as exc:
		print(f"Playwright not available for cf_clearance generation: {exc}")
		return ""

	print("Opening browser to generate cf_clearance...")
	print("If a Cloudflare challenge appears, complete it in the opened browser.")

	with sync_playwright() as p:
		browser = p.chromium.launch(headless=False)
		context = browser.new_context()
		page = context.new_page()

		try:
			page.goto(referer, wait_until="domcontentloaded", timeout=60000)
			page.wait_for_timeout(15000)
			cookies = context.cookies("https://www.marinetraffic.org")
			for cookie in cookies:
				if cookie.get("name") == "cf_clearance":
					return cookie.get("value", "")
			return ""
		finally:
			browser.close()


def bootstrap_marinetraffic_session(referer: str) -> dict[str, Any]:
	"""Warm up a browser-like session and extract available cookies/tokens.

	Cloudflare may still require an interactive browser challenge for cf_clearance.
	"""
	session = requests.Session(impersonate="chrome")

	# Hit both root and referer to let the site issue anti-CSRF and session cookies.
	session.get("https://www.marinetraffic.org/", timeout=30)
	session.get(referer, timeout=30)

	cookies = dict(session.cookies.items())
	xsrf_cookie = cookies.get("XSRF-TOKEN", "")

	return {
		"session": session,
		"cf_clearance": cookies.get("cf_clearance", ""),
		"xsrf_token": unquote(xsrf_cookie) if xsrf_cookie else "",
		"marine_traffic_session": cookies.get("marine_traffic_session", ""),
	}


def marine_traffic_vessel_autocomplete(
	query: str,
	cf_clearance: str,
	xsrf_token: str,
	marine_traffic_session: str,
	referer: str,
	session: requests.Session | None = None,
) -> dict[str, Any]:
	"""Replicates the MarineTraffic vessel autocomplete POST request.

	Tokens/cookies are short-lived; pass fresh values from your browser/devtools.
	"""
	session = session or requests.Session(impersonate="chrome")

	# Cookie values and XSRF token come from your captured browser session.
	cookie_parts = []
	if cf_clearance:
		cookie_parts.append(f"cf_clearance={cf_clearance}")
	if xsrf_token:
		cookie_parts.append(f"XSRF-TOKEN={xsrf_token}")
	if marine_traffic_session:
		cookie_parts.append(f"marine_traffic_session={marine_traffic_session}")
	cookie_header = "; ".join(cookie_parts)

	headers = {
		"accept": "application/json, text/plain, */*",
		"accept-language": "en-US,en;q=0.9",
		"content-type": "application/json",
		"dnt": "1",
		"origin": "https://www.marinetraffic.org",
		"priority": "u=1, i",
		"referer": referer,
		"sec-fetch-dest": "empty",
		"sec-fetch-mode": "cors",
		"sec-fetch-site": "same-origin",
		"x-xsrf-token": xsrf_token,
	}
	if cookie_header:
		headers["cookie"] = cookie_header

	payload = {"term": query}

	response = session.post(
		AUTOCOMPLETE_URL,
		headers=headers,
		json=payload,
		timeout=30,
	)
	response.raise_for_status()
	return response.json()


def find_specification_page_from_imo(data: dict[str, Any], imo: str) -> str | None:
	"""Find the spec page URL for an IMO in autocomplete response data."""
	vessels = data.get("vessels", [])
	if not isinstance(vessels, list):
		return None

	imo_str = str(imo).strip()
	for vessel in vessels:
		if str(vessel.get("imo", "")).strip() == imo_str:
			link = vessel.get("link", "")
			if isinstance(link, str) and link.startswith("/"):
				return f"{BASE_URL}{link}"
			if isinstance(link, str) and link.startswith("http"):
				return link

	return None



if __name__ == "__main__":
	t1 = perf_counter()
	# Keep secrets out of source control by reading from env vars.
	imo = 8716899
	verbose = False
	# query = "STENA SUPERFAST VIII"
	query = imo
	cf_clearance = os.getenv("MT_CF_CLEARANCE", "")
	xsrf_token = os.getenv("MT_XSRF_TOKEN", "")
	marine_traffic_session = os.getenv("MT_SESSION", "")
	referer = "https://www.marinetraffic.org/"

	active_session = None
	auto_generated = False
	if not all([cf_clearance, xsrf_token, marine_traffic_session]):
		boot = bootstrap_marinetraffic_session(referer)
		active_session = boot["session"]
		cf_clearance = cf_clearance or boot["cf_clearance"]
		xsrf_token = xsrf_token or boot["xsrf_token"]
		marine_traffic_session = marine_traffic_session or boot["marine_traffic_session"]
		auto_generated = True

	if not xsrf_token or not marine_traffic_session:
		raise SystemExit(
			"Could not auto-generate XSRF/session cookies. "
			"Open marinetraffic.org in a real browser once, then rerun with "
			"MT_XSRF_TOKEN and MT_SESSION."
		)

	if not cf_clearance:
		if os.getenv("MT_GENERATE_CF_CLEARANCE", "0") == "1":
			cf_clearance = try_generate_cf_clearance_with_playwright(referer)

	if not cf_clearance and verbose:
		print(
			"Warning: cf_clearance is missing. "
			"If Cloudflare challenge is active, set MT_CF_CLEARANCE from browser cookies "
			"or run with MT_GENERATE_CF_CLEARANCE=1."
		)

	if auto_generated and verbose:
		print("Generated session/token values:")
		print(f"MT_XSRF_TOKEN={xsrf_token}")
		print(f"MT_SESSION={marine_traffic_session}")
		print(f"MT_CF_CLEARANCE={cf_clearance}")

	data = marine_traffic_vessel_autocomplete(
		query=query,
		cf_clearance=cf_clearance,
		xsrf_token=xsrf_token,
		marine_traffic_session=marine_traffic_session,
		referer=referer,
		session=active_session,
	)

	t2 = perf_counter()
	print(f"Autocomplete request completed in {t2 - t1:.2f} seconds.")

	# print(data)

	url = "https://www.marinetraffic.org" + data['vessels'][0]['link']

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