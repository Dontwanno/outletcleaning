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

if __name__ == "__main__":
    search_term = "PEGASUS"
    
    raw_data = search_vessel(search_term)
    
    # Pretty print the result so you can see exactly what came back
    print("\n--- Search Results ---")
    result = json.dumps(raw_data, indent=2)
    # get id from the result and print it out
    if len(raw_data.get("results", [])) == 0:
        print("No results found for the search term.")
        exit()

    else:
        for vessel in raw_data.get("results", []):
            #print (Vessel IDs)
            print(f"Found vessel: {vessel.get('desc', 'N/A')} with IMO: {vessel.get('id', 'N/A')}")
        
        # check if all ids are equal. if so proceed, else print not same
        if all(vessel.get('id') == raw_data['results'][0].get('id') for vessel in raw_data.get("results", [])):
            print("All results have the same vessel ID. Proceeding to fetch general info...\n")

            vessel_id = raw_data.get("results", [{}])[0].get("id")
            print(f"Extracted Vessel ID: {vessel_id}")

            gen_info = get_vessel_general_info(vessel_id)
            print("\n--- General Info ---")
            print(json.dumps(gen_info, indent=2))
        else:
            print("Not all results have the same vessel ID. Cannot proceed with fetching general info.")

