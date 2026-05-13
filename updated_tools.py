from curl_cffi import requests
import urllib.parse
import time
import random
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

def get_com_session():
  # Use one the your proxies
  proxy_str = '23.229.19.94:8689:posssbti:otwqx8i74a1z' # Example from your list
  ip, port, user, pw = proxy_str.split(":")
  proxy_url = f"http://{user}:{pw}@{ip}:{port}"
  proxies = {"http": proxy_url, "https": proxy_url}
  # 1. Initialize the Session with a Fingerprint
  # This ensures all subsequent calls use the same cookies and TLS signature
  session = requests.Session(
      impersonate="chrome120",
      proxies=proxies,
      timeout=30
  )
  try:
    # STEP 1: PRE-FLIGHT (The "I'm just visiting" call)
    # We hit the home page to collect the 'cf_bm' and session cookies.
    print("Starting pre-flight: Loading homepage...")
    home_url = "https://www.marinetraffic.com/en/ais/home"
    
    home_headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.9",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1"
    }
    
    response = session.get(home_url, headers=home_headers)
    
    if response.status_code != 200:
      print(f"Pre-flight failed! Status: {response.status_code}")
      return None
    else:
      # STEP 2: HUMAN-LIKE PAUSE
      # Cloudflare tracks how fast you move. Don't be a bot.
      wait_time = random.uniform(3.5, 6.0)
      print(f"Pre-flight success. Waiting {wait_time:.2f}s...")
      time.sleep(wait_time)
      return session
          
  except Exception as e:
      print(f"An error occurred: {e}")
      return None

def scrape_marinetraffic(search_term, session: requests.Session):
    try:
        # STEP 3: THE ACTUAL SEARCH
        print(f"Executing search for: {search_term}")
        search_url = "https://www.marinetraffic.com/en/global_search/search"
        
        search_headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.9",
            # Referer is CRITICAL: it must look like you're searching FROM the site
            "referer": "https://www.marinetraffic.com/en/ais/home", 
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "x-requested-with": "XMLHttpRequest"
        }
        
        params = {"term": search_term}
        
        search_response = session.get(search_url, headers=search_headers, params=params)
        
        return search_response

    except Exception as e:
        print(f"An error occurred: {e}")
        return None


def get_org_session():
    # Use one the your proxies
    proxy_str = '23.229.19.94:8689:posssbti:otwqx8i74a1z' # Example from your list
    ip, port, user, pw = proxy_str.split(":")
    proxy_url = f"http://{user}:{pw}@{ip}:{port}"
    proxies = {"http": proxy_url, "https": proxy_url}
    # 1. Initialize the Session with a Fingerprint
    # This ensures all subsequent calls use the same cookies and TLS signature
    session = requests.Session(
        impersonate="chrome120",
        proxies=proxies,
        timeout=30
    )

    base_url = "https://www.marinetraffic.org"
    
    # 1. Warm up the session to get cookies
    session.get(f"{base_url}/", timeout=30)
    
    # 2. Extract and decode the XSRF token
    raw_token = session.cookies.get("XSRF-TOKEN")
    if not raw_token:
        print("Error: XSRF-TOKEN not found.")
        return False
    
    xsrf_token = urllib.parse.unquote(raw_token)
    
    # 3. Update the session's permanent headers
    # Using .update() merges these into the default session headers
    session.headers.update({
        "accept": "application/json, text/plain, */*",
        "content-type": "application/json",
        "origin": base_url,
        "referer": f"{base_url}/",
        "x-xsrf-token": xsrf_token,
        "x-requested-with": "XMLHttpRequest",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
    })

    # 4. HUMAN-LIKE PAUSE
    # Cloudflare tracks how fast you move. Don't be a bot.
    wait_time = random.uniform(3.5, 6.0)
    print(f"Waiting {wait_time:.2f}s...")
    time.sleep(wait_time)

    return session
  
def marine_traffic_vessel_autocomplete_org(query: str, session: requests.Session):
    base_url = "https://www.marinetraffic.org"

    payload = {"term": query}
    
    # 4. EXECUTE POST
    print(f"Searching .org for: {query}")
    endpoint = f"{base_url}/search-main-autocomplete/vessels"
    
    response = session.post(
        url=endpoint,
        # headers=headers,
        json=payload,
        timeout=30
    )
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed! Status: {response.status_code}")
        print(f"Response: {response.text[:200]}")
        return None


if __name__ == "__main__":
    org_session = get_org_session()

    result = marine_traffic_vessel_autocomplete_org("stena superfast VIII", org_session)
    print(result)
    time.sleep(random.uniform(3.5, 6.0))
    result = marine_traffic_vessel_autocomplete_org("Carnival Fascination", org_session)
    print(result)


    # Execute
    com_session = get_com_session()

    result = scrape_marinetraffic("stena superfast", com_session)

    if result and result.status_code == 200:
        print("Success!")
        print(result.json())
    else:
        print(f"Final Status: {result.status_code if result else 'No Response'}")
        # If this is still a 403, your proxy IP is the problem.
