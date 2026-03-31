import http.client
import json
import re

conn = http.client.HTTPSConnection("google.serper.dev")
payload = json.dumps([
  {"q": "YARA NAUMA, IMO number"},])
headers = {
  'X-API-KEY': '5982f293fb90d40b0fcb462c46a52b231504f4d2', # Replace with your actual key
  'Content-Type': 'application/json'
}
conn.request("POST", "/search", payload, headers)
res = conn.getresponse()
data = res.read()
results = json.loads(data.decode("utf-8"))

IMO_regex = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"

for result in results:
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
        print(f"Most likely IMO number for '{query}': {most_common_imo} (occurs {highest_count} times)")
        #print the highest count divided by the total number of IMO occurrences to get a confidence score
        confidence_score = highest_count / len(imo_numbers)
        print(f"Confidence score: {confidence_score:.2f}")
    else:
        print(f"No IMO number found for '{query}'")

conn.close()