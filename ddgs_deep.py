from ddgs import DDGS
import trafilatura
import re
import time

def get_full_page_text(url):
    try:
        downloaded = trafilatura.fetch_url(url)
        # Extract returns clean text, stripping out ads and nav bars
        return trafilatura.extract(downloaded) or ""
    except:
        return ""

def find_boat_imo(boat_name):
    search_start = time.perf_counter()
    with DDGS() as ddgs:
        query = f"{boat_name} vessel IMO number"
        # Collect top results to inspect snippets and page content
        search_results = list(ddgs.text(query, max_results=20))

    all_content = []
    for r in search_results:
        page_text = get_full_page_text(r['href'])
        # Combine the search snippet and the full page content
        all_content.append(r['body'] + "\n" + page_text)

    search_elapsed = time.perf_counter() - search_start
    return all_content, search_elapsed


def ddg_imo_search(vessel_name):
    # This function is a wrapper around the DDGS deep search to find IMO numbers for a given vessel name
    query_results, search_elapsed = find_boat_imo(vessel_name)

    IMO_regex = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"

    total_text = " ".join(query_results)

    imo_numbers = re.findall(IMO_regex, total_text)

    if imo_numbers:
        most_common_imo = max(set(imo_numbers), key=imo_numbers.count)
        highest_count = imo_numbers.count(most_common_imo)
        confidence_score = highest_count / len(imo_numbers)
        total_num_imos = len(imo_numbers)
        return most_common_imo, confidence_score, search_elapsed, total_num_imos
    else:
        return None, 0.0, search_elapsed, 0


if __name__ == "__main__":
    vessel_name = "OCEAN VICTORY (B3) - USHUAIA"
    imo, confidence, elapsed, total_imos = ddg_imo_search(vessel_name)
    print(f"Vessel Name: {vessel_name}")
    print(f"Most Likely IMO: {imo}")
    print(f"Confidence Score: {confidence:.2f}")
    print(f"Search Time: {elapsed:.2f} seconds")
    print(f"Total IMO Numbers Found: {total_imos}")
