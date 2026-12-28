import csv 
import tracemalloc
import time
from pathlib import Path


root_directory = Path(__file__).resolve().parent
data_directory = root_directory / "data" / "input"


start_time = time.perf_counter()
tracemalloc.start() 
with open (data_directory/"large_file.csv", "w", newline="", encoding="utf-8") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["CLAIM_ID", "EMPLOYER_ID", "CLAIM_DATE", "CLAIM_AMOUNT", "CLAIM_STATUS","STATE"])
    
    for i in range(1000000):  # Adjust the range for the number of rows you want to generate
        writer.writerow([1001+i,20012+i,"2023-01-01", round(1000 + (i % 5000) * 0.75, 2), "Approved" if i % 3 == 0 else "Rejected", "NY" if i % 2 == 0 else "CA"])

end_time = time.perf_counter()
_,peak = tracemalloc.get_traced_memory()
execution_time = end_time - start_time
peak_memory_kib = peak / 1024  
print(f"Execution Time: {execution_time:.4f} seconds")
print(f"Peak Memory Usage: {peak_memory_kib:.2f} KiB")
tracemalloc.stop() 