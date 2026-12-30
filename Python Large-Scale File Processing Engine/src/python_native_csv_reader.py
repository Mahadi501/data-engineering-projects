import csv
import time
import tracemalloc
from pathlib import Path
from decimal import Decimal

root_directory = Path(__file__).parent.parent.resolve()
large_file_location = root_directory / "data" / "input" / "large_file.csv"
error_log_file = root_directory / "data" / "output" / "error_log.csv"

def read_large_csv(file_path):
    """
    Read a large CSV file and return the number of rows read.

    Args:
        file_path (Path): The path to the CSV file. 
    returns 
        int: total number of claims
        float: total claim amount
        float: average claim amount
        int: number of claims per status
    """
    total_claims = 0
    total_claim_amount = 0
    average_claim_amount = 0
    claims_per_status = {}


    with (open (file_path, mode='r', newline='', encoding='utf-8') as csvfile,
        open (error_log_file,mode='w',encoding='utf-8') as errorfile
    ):
        reader = csv.DictReader(csvfile)
        error_writer = csv.writer(errorfile)
        error_writer.writerow(["row_id","Error Message"])
        for row in reader: 
            try:
                total_claims += 1
                claim_amount = Decimal(row['CLAIM_AMOUNT'])
                total_claim_amount += claim_amount
                claim_status = row['CLAIM_STATUS']
                if claim_status in claims_per_status:
                    claims_per_status[claim_status] += 1
                else:
                    claims_per_status[claim_status] = 1
            except Exception as e:
                error_writer.writerow([row,e])
                continue  # Skip rows with invalid data        

    average_claim_amount = total_claim_amount / total_claims if total_claims > 0 else 0.0
    return total_claims, total_claim_amount, average_claim_amount, claims_per_status

start_time = time.perf_counter()
tracemalloc.start()  # Start tracking memory allocations
total_claims, total_claim_amount, average_claim_amount, claims_per_status= read_large_csv(large_file_location)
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

with open(root_directory / "data" / "output" / "read_large_csv_results.csv", "w", newline="", encoding="utf-8") as perf_file:
    result_writer = csv.writer(perf_file)
    result_writer.writerow(["TOTAL_CLAIMS", "TOTAL_CLAIM_AMOUNT", "AVERAGE_CLAIM_AMOUNT", "TOTAL_APPROVED_CLAIMS", "TOTAL_REJECTED_CLAIMS", "EXECUTION_TIME_SECONDS", "PEAK_PYTHON_MEMORY_KIB"])
    result_writer.writerow([total_claims, total_claim_amount, average_claim_amount, total_approved_claims, total_rejected_claims, execution_time, peak_memory_kib])

