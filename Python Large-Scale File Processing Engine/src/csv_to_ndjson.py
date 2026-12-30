import json
import csv
from pathlib import Path
import time
import tracemalloc
import os
import pandas as pd

root_directory = Path(__file__).parent.parent.resolve()
input_file_path = root_directory / "data" / "input" / "large_file.csv"
output_path = root_directory / "data" / "output" / "output.jsonl"
error_file_path = root_directory / "data" / "output" / "json_conversation_error.csv"



def csv_to_ndjson_convertor(input_file_path,output_path,error_file_path):
    if not input_file_path.exists():
        print(f"The location does not exists: {input_file_path}") 

    elif not input_file_path.is_file():
        print(f"The location is not a file: {input_file_path}")

    elif  (input_file_path.stat().st_size) == 0:
        print(f"Empty File: {input_file_path}") 

    else: 
        row_counter = 0
        error_count = 0
        with (open(input_file_path,mode = "r",encoding="utf-8") as input_file,open(error_file_path,mode = "w",encoding="utf-8") as error_file,open(output_path,mode = "w",encoding="utf-8") as output_file):
            
            reader = csv.DictReader(input_file)
            error_writer = csv.writer(error_file)
            for row in reader:
                try:
                    output_file.write(json.dumps(row) + "\n")
                    row_counter += 1
                except (ValueError,KeyError,TypeError) as recordlevelerror:

                    error_writer.writerow(list(row.values()) + [f"Line {row_counter}:{recordlevelerror}"])  
                    error_count += 1     

            if  row_counter == 0: 
                print(f"Input File has header but no data: {input_file_path}")  
        os.replace(output_path,root_directory / "data" / "output" / "outfile_completed.jsonl")          
                
start_time = time.perf_counter()
tracemalloc.start()
csv_to_ndjson_convertor(input_file_path,output_path,error_file_path)
_,peak = tracemalloc.get_traced_memory()
end_time = time.perf_counter()
tracemalloc.stop()
execution_time = end_time - start_time
print(f"Execution Time: {execution_time:.6f} seconds")
print(f"Peak Memory Usage:{peak/1024} KiB")



