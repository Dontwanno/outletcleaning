import polars as pl
import requests
import threading
import os
import time
import re
from queue import Queue
from bs4 import BeautifulSoup
from tqdm import tqdm

# --- CONFIGURATION ---
BASE_URL = "https://noaaocm.blob.core.windows.net/ais/csv2/csv2025/"
INDEX_URL = BASE_URL + "index.html"
TEMP_DIR = "./temp_ais_files"
OUTPUT_FILE = "master_vessel_lookup_2025.parquet"
LOG_FILE = "processed_files.log"  # Keeps track of finished days
MAX_BUFFER = 2                    # Prevents disk from filling up

# Ensure environment is ready
os.makedirs(TEMP_DIR, exist_ok=True)
download_queue = Queue(maxsize=MAX_BUFFER)

def get_processed_files():
    if not os.path.exists(LOG_FILE): return set()
    with open(LOG_FILE, 'r') as f:
        return set(line.strip() for line in f)

def mark_as_processed(filename):
    with open(LOG_FILE, 'a') as f:
        f.write(f"{filename}\n")

# --- 1. PRODUCER: The Downloader ---
def downloader():
    processed = get_processed_files()
    
    try:
        response = requests.get(INDEX_URL)
        soup = BeautifulSoup(response.text, 'html.parser')
        all_links = [a['href'] for a in soup.find_all('a') if a['href'].endswith('.csv.zst')]
    except Exception as e:
        print(f"❌ Could not reach NOAA index: {e}")
        return

    links_to_do = [l for l in all_links if l not in processed]
    
    # Overall Progress Bar (Top)
    overall_pbar = tqdm(total=len(all_links), initial=len(processed), desc="📈 Overall Year Progress", position=0)

    for link in links_to_do:
        file_url = BASE_URL + link
        local_path = os.path.join(TEMP_DIR, link)
        
        try:
            with requests.get(file_url, stream=True) as r:
                r.raise_for_status()
                total_size = int(r.headers.get('content-length', 0))
                
                # Individual File Progress Bar (Bottom)
                with tqdm(total=total_size, unit='B', unit_scale=True, desc=f"⬇️ {link}", position=1, leave=False) as fbar:
                    with open(local_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=65536):
                            f.write(chunk)
                            fbar.update(len(chunk))
            
            # Hand off to the processor
            download_queue.put((local_path, overall_pbar))
            
        except Exception as e:
            tqdm.write(f"⚠️ Download failed for {link}: {e}")
    
    download_queue.put(None) # Signal for processor to stop

# --- 2. CONSUMER: The Processor ---
def processor():
    # Load existing master if it exists (Recovery Mode)
    if os.path.exists(OUTPUT_FILE):
        tqdm.write(f"📂 Found existing data. Resuming from {OUTPUT_FILE}...")
        master_df = pl.read_parquet(OUTPUT_FILE)
    else:
        master_df = None

    # Target: Passenger (60-69), Cargo (70-79), Tankers (80-89)
    vessel_types = list(range(60, 90))

    while True:
        item = download_queue.get()
        if item is None: break 
        
        file_path, overall_pbar = item
        filename = os.path.basename(file_path)
        
        try:
            # Polars native .zst read
            day_df = pl.read_csv(file_path, infer_schema_length=10000)
            
            # Cleaning Logic: Cast types, strip "IMO" prefix, filter valid ships
            day_lookup = (
                day_df.with_columns([
                    pl.col("imo").str.replace(r"^IMO", "").cast(pl.Int64, strict=False),
                    pl.col("vessel_type").cast(pl.Int64, strict=False)
                ])
                .filter(
                    (pl.col("vessel_type").is_in(vessel_types)) & 
                    (pl.col("imo").is_not_null()) & 
                    (pl.col("imo") > 0) &
                    (pl.col("vessel_name").is_not_null())
                )
                .select(["vessel_name", "imo"])
                .unique(subset=["vessel_name"])
                .with_columns(
                    pl.col("vessel_name").str.to_uppercase().str.strip_chars()
                )
            )
            
            # Append to master and deduplicate
            if master_df is None:
                master_df = day_lookup
            else:
                master_df = pl.concat([master_df, day_lookup]).unique(subset=["vessel_name"])
            
            # SAVE AFTER EVERY FILE (Safety First)
            master_df.write_parquet(OUTPUT_FILE)
            mark_as_processed(filename)
            overall_pbar.update(1)
            
        except Exception as e:
            tqdm.write(f"❌ Error processing {filename}: {e}")
        
        # Cleanup file to save disk space
        if os.path.exists(file_path): os.remove(file_path)
        download_queue.task_done()

    if master_df is not None:
        tqdm.write(f"🏁 FINISHED. Total unique vessels captured: {len(master_df)}")

# --- EXECUTION ---
if __name__ == "__main__":
    tqdm.write("🚀 Starting Maritime Data Recovery Pipeline...")
    
    t1 = threading.Thread(target=downloader, daemon=True)
    t2 = threading.Thread(target=processor)

    t1.start()
    t2.start()

    t2.join()