import asyncio
import concurrent.futures
import functools
import gzip
import os
import shutil
import time
import urllib.request
from typing import Dict, List
from multiprocessing import Value, get_context

URL = "http://storage.googleapis.com/books/ngrams/books/googlebooks-eng-all-1gram-20120701-a.gz"
GZ_PATH = "googlebooks-eng-all-1gram-20120701-a.gz"
TXT_PATH = "googlebooks-eng-all-1gram-20120701-a"


_map_progress = None


def ensure_dataset():
    if not os.path.exists(TXT_PATH):
        
        if not os.path.exists(GZ_PATH):
            urllib.request.urlretrieve(URL, GZ_PATH)
        with gzip.open(GZ_PATH, "rb") as fin, open(TXT_PATH, "wb") as fout:
            shutil.copyfileobj(fin, fout)
    else:
        print("Dataset is there")

def partition_file(filepath, chunk_size):
    chunk = []

    with open(filepath, encoding = "utf-8") as f:
        for line in f:
            chunk.append(line)
            if len(chunk)>=chunk_size:
                yield chunk 
                chunk = []
        if chunk:
            yield chunk

def _init_child(progress):
    global _map_progress
    _map_progress = progress

def map_freq(chunk):
    global _map_progress 
    counter = {}

    for line in chunk:
        parts = line.split('\t') # tab ist Separator 
        if len(parts) >= 3:
            word = parts[0]
            count = int(parts[2])
            if word in counter:
                counter[word] += count
            else:
                counter[word] = count
    
    if _map_progress is not None:
        with _map_progress.get_lock():
            _map_progress.value += 1

    return counter

async def progress_report(progress, total, done_event):
    while True:
        with progress.get_lock():
            done = progress.value
        print(f"Progress finished {done}/{total} tasks")
        await asyncio.sleep(1.0)
        if done_event.is_set():
            break

def merge_dictionaries(first,second):
    merged = first
    for key, val in second.items():
        if key in merged:
            merged[key] += val
        else:
            merged[key] = val
    return merged         

async def main():
    loop = asyncio.get_running_loop()
    
    chunk_size=60_000
    chunks = list(partition_file(TXT_PATH, chunk_size))
    total_chunks = len(chunks)

    ctx = get_context("spawn")
    progress_val = ctx.Value("i", 0)

    done_flag = asyncio.Event()

    reporter = asyncio.create_task(progress_report(progress_val, total_chunks, done_flag))

    start = time.time()
    with concurrent.futures.ProcessPoolExecutor(
        initializer=_init_child,
        initargs=(progress_val,),       
        mp_context = ctx, 
        #max_workers = 4,
        ) as pool:

        futures = [
            loop.run_in_executor(pool, map_freq, chunk) for chunk in chunks
        ]

        results = await asyncio.gather(*futures)
    
    done_flag.set()
    await reporter

    fin_result = functools.reduce(merge_dictionaries, results)
    print(fin_result["Aardvark"])

    end = time.time()

    print(f"{end - start:.4f}s")

if __name__ == "__main__":
    ensure_dataset()
    asyncio.run(main())

    # TODO 
    # Aardvark zählen wie oft es vorkommt 

    # Aardvark YEAR 5
    # Aardvark YEAR 9
    # Aardvark YEAR 10
    #  Zeilen holen, wo Aardvark steht 
    # und die match_count aufsummieren
