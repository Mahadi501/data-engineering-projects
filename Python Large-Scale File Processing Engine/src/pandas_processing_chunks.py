import pandas as pd
from pathlib import Path
import tracemalloc
import time
from decimal import Decimal
import numpy as np
import csv

root_directory = Path(__file__).parent.parent.resolve()
file_path = root_directory / "data" / "input" / "large_file.csv"

def pandas_file_read_in_chunks(file_path,chunk_size):
    total_claims = 0
    total_claim_amount = 0 
    claims_statuses = {}
    df_chunks_itr = pd.read_csv(file_path,header=0,converters={"CLAIM_AMOUNT": lambda x: Decimal(x) if x else Decimal("0")},chunksize=chunk_size)
    for chunk in df_chunks_itr:
        total_claims += len(chunk["CLAIM_ID"])
        total_claim_amount += chunk["CLAIM_AMOUNT"].sum()
        claim_status_chunks_cnt = chunk['CLAIM_STATUS'].value_counts()
        for status,count in claim_status_chunks_cnt.items():
            claims_statuses[status] = claim_status_chunks_cnt.get(status,0) + count
    average_claim_amount =   total_claim_amount / total_claims     

    return total_claims,total_claim_amount,average_claim_amount,claims_statuses

chunk_sizes = [50000,100000,200000]
# Finding the optimal chunk size while keeping performance still high
with open(root_directory / "data" / "output" / "pd_read_large_csv_benchmark_results.csv","w",encoding='utf-8') as result_file:
        csv_writer = csv.writer(result_file)
        csv_writer.writerow(["Chunk_Size","Excution_Time_seconds","Peak_Memory_Usage_KiB"])
        for chunk_size in chunk_sizes:
            for iter in range(3):
                start_time = time.perf_counter()
                tracemalloc.start() 
                total_claims, total_claim_amount, average_claim_amount, claims_per_status  = pandas_file_read_in_chunks(file_path,chunk_size)
                _,peak = tracemalloc.get_traced_memory()
                total_approved_claims = claims_per_status.get('Approved', 0)
                total_rejected_claims =  claims_per_status.get('Rejected', 0)  
                peak_memory_kib = peak / 1024  # Convert peak memory usage to kilobytes
                end_time = time.perf_counter()
                execution_time = end_time - start_time
                tracemalloc.stop()  # Stop tracking memory allocations
                csv_writer.writerow([iter,chunk_size,execution_time,peak_memory_kib])


             

