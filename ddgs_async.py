import asyncio
import re
import time
from asyncddgs import aDDGS
from pprint import pprint

# Regex for IMO (7 digits)
IMO_REGEX = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"

async def fetch_imo(vessel_name, session):
    """Asynchronously search for a single vessel's IMO."""
    query = f"{vessel_name}, IMO number"
    try:
        # Reduced max_results to 10 to speed up parsing; usually enough for IMO
        results = await session.text(query, max_results=20)
        bodies = [r["body"] for r in results]
        total_text = " ".join(bodies)
        
        imo_numbers = re.findall(IMO_REGEX, total_text)
        
        if imo_numbers:
            most_common = max(set(imo_numbers), key=imo_numbers.count)
            confidence = imo_numbers.count(most_common) / len(imo_numbers)
            return {"vessel": vessel_name, "imo": most_common, "confidence": round(confidence, 2), "total_imos_found": len(imo_numbers)}
    except Exception as e:
        return {"vessel": vessel_name, "error": str(e)}
    
    return {"vessel": vessel_name, "imo": None, "confidence": 0.0}

async def bulk_search(vessel_list):
    """Run all searches in parallel using a single session."""
    async with aDDGS(
    headers=None,
    proxy=None,
    timeout=10,
    verify=True,
    enable_rate_limit=True,
    min_request_interval=20.0,
    delay_if_needed=0.75
) as ddgs:
        tasks = [fetch_imo(vessel, ddgs) for vessel in vessel_list]
        return await asyncio.gather(*tasks)

if __name__ == "__main__":
    boats = ["OCEAN VICTORY", "STENA SUPERFAST VIII", "MAERSK MC-KINNEY MOLLER"]
    
    start = time.perf_counter()
    # Run the event loop
    results = asyncio.run(bulk_search(boats))
    end = time.perf_counter()
    
    pprint(results)
    print(f"\nProcessed {len(boats)} boats in {end - start:.2f} seconds")