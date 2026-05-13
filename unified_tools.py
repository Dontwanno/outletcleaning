from curl_cffi import requests
import json
import re

def is_valid_imo(imo):
    """Checks if a 7-digit IMO is valid using the official checksum."""
    imo_str = str(imo).strip()
    if not (imo_str.isdigit() and len(imo_str) == 7):
        return False
    
    digits = [int(d) for d in imo_str]
    # Checksum: (D1*7 + D2*6 + D3*5 + D4*4 + D5*3 + D6*2) % 10 == D7
    total = sum(digits[i] * (7 - i) for i in range(6))
    return (total % 10) == digits[6]

def find_imo_in_text(text):
    # Find all 7-digit numbers that could be IMO numbers
    imo_candidates = re.findall(r'\b\d{7}\b', text)
    valid_imo_numbers = [imo for imo in imo_candidates if is_valid_imo(imo)]
    return valid_imo_numbers

def clean_outlet_name(name):
    if not name or str(name).lower() == 'nan': 
        return ""
    
    # Strip invisible characters and normalize
    name = str(name).encode('ascii', 'ignore').decode('ascii').upper().strip()
    
    # 1. Remove all single and double quotes
    name = re.sub(r'[\'"]', '', name)
    
    # 2. Remove leading distributor ID numbers 
    name = re.sub(r'^\s*\d+\s*', '', name)
    
    # 3. *** MOVED UP *** AGGRESSIVE TRIP CODES
    # We must remove these BEFORE maritime prefixes. Otherwise, the "CS" 
    # in "CS-0804" gets ripped out by the prefix rule, leaving behind a broken "-0804".
    # This now hunts down ANY pattern like "BY-0067" or "CS-0804" anywhere.
    name = re.sub(r'\s*[:\-]?\s*\b[A-Z]{2,4}\s*[-]?\s*\d{3,5}\b', '', name)
    
    # 4. Remove maritime prefixes anywhere in the string (MV, M/V, MT, CS, RV)
    name = re.sub(r'\b(M/?V|MT|CS|R/?V)\b', '', name)
    
    # 5. Remove balanced parentheses
    name = re.sub(r'\s*\(.*?\)', '', name)
    
    # 6. Remove unclosed trailing parentheses
    name = re.sub(r'\s*\([^)]*$', '', name)
    
    # 7. Remove trailing 5 to 7 digit numbers (e.g., IMOs that made it this far)
    name = re.sub(r'\s*[:\-]?\s*\d{5,7}$', '', name)
    
    # 8. Clean up multiple spaces
    return re.sub(r'\s+', ' ', name).strip()

def search_vessel(term):
    # This creates a session that perfectly impersonates the Chrome browser from your trace
    session = requests.Session(impersonate="chrome")
    
    print("Establishing session to grab Cloudflare cookies...")
    # 1. Visit the main domain first to naturally acquire the __cf_bm and cf_clearance cookies
    session.get("https://www.marinetraffic.com/en/ais/home/")
    
    # 2. Replicate the exact headers from your Chrome DevTools trace
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        "referer": "https://www.marinetraffic.com/en/ais/details/ships/shipid:198407",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-requested-with": "XMLHttpRequest"
        # Note: curl_cffi handles the user-agent, dnt, and sec-ch-ua headers automatically
    }
    
    print(f"Executing search for: '{term}'...")
    url = "https://www.marinetraffic.com/en/global_search/search"
    params = {
        "term": term
    }

    try:
        # 3. Make the exact GET request your browser made
        response = session.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            return response.json()
        else:
            return f"Error: Status {response.status_code} - {response.text}"
            
    except Exception as e:
        return f"Request failed: {str(e)}"

def get_vessel_imo(term):
    pass


"""
{
  "results": [
    {
      "desc": "STENA SUPERFAST VIII [GB]",
      "type": "IMO",
      "typeId": 3,
      "url": "/en/ais/details/ships/shipid:198407",
      "value": 9198953,
      "id": 198407,
      "meta": {
        "typeColorId": 6
      },
      "inFleet": 0,
      "userId": null,
      "flag": null,
      "extendedInfo": null
    }
  ],
  "hasMoreResults": false
}
"""

def get_vessel_general_info(vessel_id):
    # Spin up our Chrome impersonator
    session = requests.Session(impersonate="chrome")
    
    print("Establishing session to grab Cloudflare cookies...")
    # 1. Hit the homepage first to silently pass the browser check
    session.get("https://www.marinetraffic.com/en/ais/home/")
    
    # 2. Set up the specific request for the general info endpoint
    url = f"https://www.marinetraffic.com/en/vessels/{vessel_id}/general"
    
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        # We dynamically set the referer to make it look like we clicked from the ship's page
        "referer": f"https://www.marinetraffic.com/en/ais/details/ships/shipid:{vessel_id}",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-requested-with": "XMLHttpRequest"
    }
    
    print(f"Fetching general info for vessel ID: {vessel_id}...")

    try:
        # 3. Make the GET request
        response = session.get(url, headers=headers)
        
        if response.status_code == 200:
            # Most MT endpoints return JSON, but we'll add a fallback just in case it returns an HTML snippet
            try:
                return response.json()
            except json.JSONDecodeError:
                return response.text
        else:
            return f"Error: Status {response.status_code} - {response.text}"
            
    except Exception as e:
        return f"Request failed: {str(e)}"



from curl_cffi import requests
import json
import re


def is_valid_imo(imo):
    """Checks if a 7-digit IMO is valid using the official checksum."""
    imo_str = str(imo).strip()
    if not (imo_str.isdigit() and len(imo_str) == 7):
        return False
    
    digits = [int(d) for d in imo_str]
    # Checksum: (D1*7 + D2*6 + D3*5 + D4*4 + D5*3 + D6*2) % 10 == D7
    total = sum(digits[i] * (7 - i) for i in range(6))
    return (total % 10) == digits[6]

def find_imo_in_text(text):
    # Find all 7-digit numbers that could be IMO numbers
    imo_candidates = re.findall(r'\b\d{7}\b', text)
    valid_imo_numbers = [imo for imo in imo_candidates if is_valid_imo(imo)]
    return valid_imo_numbers

def clean_vessel_name(name):
    if not name or str(name).lower() == 'nan': 
        return ""
    
    # Strip invisible characters and normalize
    name = str(name).encode('ascii', 'ignore').decode('ascii').upper().strip()
    
    # 1. Remove all single and double quotes
    name = re.sub(r'[\'"]', '', name)
    
    # 2. Remove leading distributor ID numbers 
    name = re.sub(r'^\s*\d+\s*', '', name)
    
    # 3. *** MOVED UP *** AGGRESSIVE TRIP CODES
    # We must remove these BEFORE maritime prefixes. Otherwise, the "CS" 
    # in "CS-0804" gets ripped out by the prefix rule, leaving behind a broken "-0804".
    # This now hunts down ANY pattern like "BY-0067" or "CS-0804" anywhere.
    name = re.sub(r'\s*[:\-]?\s*\b[A-Z]{2,4}\s*[-]?\s*\d{3,5}\b', '', name)
    
    # 4. Remove maritime prefixes anywhere in the string (MV, M/V, MT, CS, RV)
    name = re.sub(r'\b(M/?V|MT|CS|R/?V)\b', '', name)
    
    # 5. Remove balanced parentheses
    name = re.sub(r'\s*\(.*?\)', '', name)
    
    # 6. Remove unclosed trailing parentheses
    name = re.sub(r'\s*\([^)]*$', '', name)
    
    # 7. Remove trailing 5 to 7 digit numbers (e.g., IMOs that made it this far)
    name = re.sub(r'\s*[:\-]?\s*\d{5,7}$', '', name)
    
    # 8. Clean up multiple spaces
    return re.sub(r'\s+', ' ', name).strip()

def get_session():
    # This creates a session that perfectly impersonates the Chrome browser from your trace
    session = requests.Session(impersonate="chrome120")
    
    print("Establishing session to grab Cloudflare cookies...")
    # Visit the main domain first to naturally acquire the __cf_bm and cf_clearance cookies
    session.get("https://www.marinetraffic.com/en/ais/home/")

    return session

def search_vessel(term=None, session=None):
    # Replicate the exact headers from your Chrome DevTools trace
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        "referer": "https://www.marinetraffic.com/en/ais/details/ships/shipid:198407",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-requested-with": "XMLHttpRequest"
        # Note: curl_cffi handles the user-agent, dnt, and sec-ch-ua headers automatically
    }
    
    url = "https://www.marinetraffic.com/en/global_search/search"
    params = {
        "term": term
    }

    try:
        # Make the exact GET request your browser made
        response = session.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            return response.json()
        else:
            return f"Error: Status {response.status_code} - {response.text}"
            
    except Exception as e:
        return f"Request failed: {str(e)}"

def get_vessel_imo(term):
    pass


"""
{
  "results": [
    {
      "desc": "STENA SUPERFAST VIII [GB]",
      "type": "IMO",
      "typeId": 3,
      "url": "/en/ais/details/ships/shipid:198407",
      "value": 9198953,
      "id": 198407,
      "meta": {
        "typeColorId": 6
      },
      "inFleet": 0,
      "userId": null,
      "flag": null,
      "extendedInfo": null
    }
  ],
  "hasMoreResults": false
}
"""

def get_vessel_general_info(vessel_id, session):
    # 2. Set up the specific request for the general info endpoint
    url = f"https://www.marinetraffic.com/en/vessels/{vessel_id}/general"
    
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        # We dynamically set the referer to make it look like we clicked from the ship's page
        "referer": f"https://www.marinetraffic.com/en/ais/details/ships/shipid:{vessel_id}",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-requested-with": "XMLHttpRequest"
    }
    
    try:
        # 3. Make the GET request
        response = session.get(url, headers=headers)
        
        if response.status_code == 200:
            # Most MT endpoints return JSON, but we'll add a fallback just in case it returns an HTML snippet
            try:
                return response.json()
            except json.JSONDecodeError:
                return response.text
        else:
            return f"Error: Status {response.status_code} - {response.text}"
            
    except Exception as e:
        return f"Request failed: {str(e)}"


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


def bootstrap_marinetraffic_session(referer: str, proxies: dict = None) -> dict[str, Any]:
    """Modified to support proxies during the initial warmup phase."""
    # Use the impersonate feature to look like a real browser
    session = requests.Session(impersonate="chrome")
    
    # Hit root and referer using your proxies to get cookies
    session.get("https://www.marinetraffic.org/", timeout=30, proxies=proxies)
    session.get(referer, timeout=30, proxies=proxies)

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
     print("test")