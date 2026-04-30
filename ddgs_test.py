from ddgs import DDGS
import re
import time

def find_boat_imo(boat_name):
    search_start = time.perf_counter()
    with DDGS() as ddgs:
        # We add "IMO" to the query to force maritime results
        query = f"{boat_name}, IMO number"
        results = [r["body"] for r in ddgs.text(query, max_results=20)]

    search_elapsed = time.perf_counter() - search_start
    return results, search_elapsed


def ddg_imo_search(vessel_name):
    # This function is a wrapper around the DDGS search to find IMO numbers for a given vessel name
    query_results, search_elapsed = find_boat_imo(vessel_name)
    
    IMO_regex = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"
    
    total_text = " ".join(query_results)
    
    imo_numbers = re.findall(IMO_regex, total_text)
    
    if imo_numbers:
        most_common_imo = max(set(imo_numbers), key=imo_numbers.count)
        highest_count = imo_numbers.count(most_common_imo)
        confidence_score = highest_count / len(imo_numbers)
        total_num_imos = len(imo_numbers)
        return vessel_name, most_common_imo, confidence_score, total_num_imos
    else:
        return vessel_name, None, 0.0, 0
    
if __name__ == "__main__":
    vessel_name = "Star voyage"
    vessel_name, imo, confidence, total_imos = ddg_imo_search(vessel_name)
    print(f"Vessel Name: {vessel_name}")
    print(f"Most Likely IMO: {imo}")
    print(f"Confidence Score: {confidence:.2f}")
    print(f"Total IMO Numbers Found: {total_imos}")