import http.client
import json
import re

def serper_batch_imo_search(vessel_names):
    conn = http.client.HTTPSConnection("google.serper.dev")
    payload = json.dumps([
        {"q": f"{vessel_name}, IMO number"} for vessel_name in vessel_names
    ])
    headers = {
    'X-API-KEY': '6a43727030ef3d7499ffcefab805d8cb7f6a5284', # Replace with your actual key
    'Content-Type': 'application/json'
    }
    conn.request("POST", "/search", payload, headers)
    res = conn.getresponse()
    data = res.read()
    results = json.loads(data.decode("utf-8"))

    IMO_regex = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"

    results_list = []

    for i, result in enumerate(results):
        # Serper returns 'searchParameters' which contains the original query 'q'
        query = result.get("searchParameters", {}).get("q", "Unknown Query")
        
        # Combine all text from snippets and titles to search for the IMO
        combined_text = ""
        
        # 1. Check Answer Box (most accurate if available)
        if "answerBox" in result:
            combined_text += f" {result['answerBox'].get('snippet', '')} {result['answerBox'].get('title', '')}"
        
        # 2. Check Organic Results
        if "organic" in result:
            for item in result["organic"]:
                combined_text += f" {item.get('title', '')} {item.get('snippet', '')}"

        # findall IMO numbers in the aggregated text
        imo_numbers = re.findall(IMO_regex, combined_text)
        
        if imo_numbers:
            most_common_imo = max(set(imo_numbers), key=imo_numbers.count)
            highest_count = imo_numbers.count(most_common_imo)
            confidence_score = highest_count / len(imo_numbers)
            total_num_imos = len(imo_numbers)
            results_list.append((vessel_names[i], most_common_imo, confidence_score, total_num_imos))
        else:
            results_list.append((vessel_names[i], None, 0.0, 0))

    conn.close()
    return results_list

if __name__ == "__main__":
    vessel_names = ["OCEAN VICTORY (B3) - USHUAIA", "STENA SUPERFAST VIII"]
    results = serper_batch_imo_search(vessel_names)
    print(results)