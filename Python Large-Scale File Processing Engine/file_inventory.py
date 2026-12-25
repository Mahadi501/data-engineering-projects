from pathlib import Path
from datetime import datetime
import csv
import os
import time
import tracemalloc


project_directory = Path(__file__).resolve().parent
data_directory = project_directory / "data" / "input"
process_log_file = project_directory / "data" / "output" / "process_log.csv"
file_inventory_file = project_directory / "data" / "output" / "file_inventory.csv"
performance_results_file = project_directory / "data" / "output" / "performance_results.csv"
total_files_processed = 0

        
def create_file_inventory(data_directory):
    """
    Create an output csv file containing file inventory for the specified data directory.

    Args:
        data_directory (Path): The path to the data directory.
        """
    if not data_directory.exists():
        raise FileNotFoundError(f"The specified data directory '{data_directory}' does not exist.")
    
    if not data_directory.is_dir():
        raise NotADirectoryError(f"The specified path '{data_directory}' is not a directory.")

    with (  open(file_inventory_file, 'w', newline='') as csvfile,
            open(process_log_file, 'w', newline='') as logfile
    ):
        inv_writer = csv.writer(csvfile)
        log_writer = csv.writer(logfile)
        inv_writer.writerow(["COMPLETE_PATH", "FILE_NAME", "FILE_EXTENSION", "FILE_SIZE", "CREATION_DT", "LAST_MODIFIED_DT"])
        log_writer.writerow(["FILE_NAME", "STATUS","ERROR_MESSAGE"])    

        for file_path in data_directory.iterdir():
            if not file_path.is_file():
                continue  # Skip directories and non-file entries

            try:
                file_stats = file_path.stat()

                # converting creation time stat into a date time format 
                creation_date = datetime.fromtimestamp(file_stats.st_birthtime)

                # converting last modified time stat into a date time format 
                last_modified_date = datetime.fromtimestamp(file_stats.st_mtime)

                inv_writer.writerow([file_path, file_path.name, file_path.suffix, file_stats.st_size, creation_date, last_modified_date])
                log_writer.writerow([file_path.name,'Success'])  

            except Exception as e:
                log_writer.writerow([file_path.name,'Failed', str(e)])
                continue  # Skip this file and continue with the next one

if process_log_file.exists():
    with open(process_log_file,"r",encoding="utf-8",newline="") as log_file:
        reader = csv.reader(log_file)
        next(reader,None)  # Skip the header row
        rows = list(reader)
        total_files_processed = len(rows)
else: 
    total_files_processed = 0        

with open(performance_results_file,"w",encoding="utf-8") as perf_file:

    writer = csv.writer(perf_file)

    for iter in range(6):  # Adjust the range for the number of iterations you want to test
    
        tracemalloc.start()  # Start tracking memory allocations

        time_start = time.perf_counter()  # Start measuring execution time   

        create_file_inventory(data_directory)

        end_time = time.perf_counter()  # End measuring execution time
        duration = end_time - time_start  # Calculate the duration of the function execution
        _, peak = tracemalloc.get_traced_memory()  # Get current and peak memory usage

        tracemalloc.stop()  # Stop tracking memory allocations

        peak_memory_kb = peak / 1024  # Convert peak memory usage to kilobytes

        throughput = total_files_processed / duration if duration > 0 else 0 

        if iter == 0:
            writer.writerow(["ITERATION","FILES_PROCESSED","EXECUTION_TIME_SECONDS","PEEK_PYTHON_MEMORY","THROUGHPUT_FILES_PER_SECOND"])
        else: 
            writer.writerow([iter, total_files_processed, duration, peak_memory_kb, throughput])


 




