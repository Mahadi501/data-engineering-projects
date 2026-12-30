import pandas as pd
import tracemalloc
import time
from pathlib import Path
from decimal import Decimal
import csv




root_directory = Path(__file__).parent.parent.resolve()
large_csv_file = root_directory / "data" / "input" / "large_file.csv"

def pandas_read_large_file(file_path):

    large_csv_file = pd.read_csv(file_path,converters={"CLAIM_AMOUNT": lambda x: Decimal(x) if x else Decimal("0")})

    total_claims = len(large_csv_file['CLAIM_ID'])
    total_claims_amount = large_csv_file["CLAIM_AMOUNT"].sum()
    avg_claim_amount = total_claims_amount/total_claims if total_claims > 0 else 0

    claims_per_status =   (large_csv_file.groupby("CLAIM_STATUS")["CLAIM_ID"].count()).to_dict()

    return total_claims,total_claims_amount,avg_claim_amount,claims_per_status

start_time = time.perf_counter()
tracemalloc.start()  # Start tracking memory allocations

total_claims, total_claim_amount, average_claim_amount, claims_per_status= pandas_read_large_file(large_csv_file)

total_approved_claims = claims_per_status.get('Approved', 0)
total_rejected_claims =  claims_per_status.get('Rejected', 0)  

end_time = time.perf_counter()
_, peak = tracemalloc.get_traced_memory()  # Get current and peak memory usage
execution_time = end_time - start_time
peak_memory_kib = peak / 1024  # Convert peak memory usage to kilobytes

print(f"Total Claims: {total_claims}")
print(f"Total Claim Amount: {total_claim_amount:.2f}")
print(f"Average Claim Amount: {average_claim_amount:.2f}")
print(f"Total Approved Claims: {total_approved_claims}")
print(f"Total Rejected Claims: {total_rejected_claims}")
print(f"Execution Time: {execution_time:.4f} seconds")
print(f"Peak Memory Usage: {peak_memory_kib:.2f} KiB")
tracemalloc.stop()  # Stop tracking memory allocations

with open(root_directory / "data" / "output" / "pd_read_large_csv_results.csv", "w", newline="", encoding="utf-8") as perf_file:
    result_writer = csv.writer(perf_file)
    result_writer.writerow(["TOTAL_CLAIMS", "TOTAL_CLAIM_AMOUNT", "AVERAGE_CLAIM_AMOUNT", "TOTAL_APPROVED_CLAIMS", "TOTAL_REJECTED_CLAIMS", "EXECUTION_TIME_SECONDS", "PEAK_PYTHON_MEMORY_KIB"])
    result_writer.writerow([total_claims, total_claim_amount, average_claim_amount, total_approved_claims, total_rejected_claims, execution_time, peak_memory_kib])
