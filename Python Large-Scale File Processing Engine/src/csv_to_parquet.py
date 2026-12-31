import pyarrow as pa
import pyarrow.csv as pv
import pyarrow.parquet as pq
from pathlib import Path
import os
import pandas as pd
import time
import tracemalloc

root_directory = Path(__file__).parent.parent.resolve()
file_path = root_directory / "data" / "input" / "large_file.csv"
output_path = root_directory / "data" / "output" / "large_file.parquet"
output_path_complete = root_directory / "data" / "output" / "large_file_complete.parquet"

# Parquet Schema
schema = pa.schema([
        pa.field('CLAIM_ID',pa.int64()),
        pa.field('EMPLOYER_ID',pa.int64()),
        pa.field('CLAIM_DATE',pa.date32()),
        pa.field('CLAIM_AMOUNT',pa.decimal128(12,2)),
        pa.field('CLAIM_STATUS',pa.string()),
        pa.field('STATE',pa.string())
])


def csv_to_parquet_convertor(input_file_path,output_file_path,output_path_complete,schema):
    rows_processed = 0
    if not input_file_path.exists():
        raise FileNotFoundError
    
    elif not input_file_path.is_file():
        raise IsADirectoryError

    elif (input_file_path.stat().st_size)  == 0:
        raise ValueError

    else: 
        # read the csv file using pyarrow
        convert_options = pv.ConvertOptions(column_types = schema)
        read_options = pv.ReadOptions(block_size = 10_485_760) # approximately 10mb per chunk
        with pv.open_csv(input_file_path,convert_options = convert_options,read_options =read_options) as reader:
            with pq.ParquetWriter(output_file_path,schema=schema,compression='snappy') as writer: 
                try:    
                    for i,batch in enumerate(reader,start=1):
                        rows_processed += batch.num_rows
                        # print(f"Batch Number {i} and rows written are: {batch.num_rows}")
                        writer.write_batch(batch)
                except (ValueError,KeyError,TypeError) as recordlevelerror:    
                    print(f"Failed because of Exception: {recordlevelerror}") 
                    raise
            parquet_metadata = pq.read_metadata(output_file_path)
            if  rows_processed ==  (parquet_metadata.num_rows):         
                os.replace(output_file_path,output_path_complete)
                return parquet_metadata.num_rows
            else: 
                raise ValueError(
                    f"Row Mismatch: Expected {rows_processed},"
                    f"Found {parquet_metadata.num_rows}"
                )  


# Quick check to see how to read in batches 
def read_parquet_file(input_file_path):
    parquet_file = pq.ParquetFile(input_file_path)
    for batch in parquet_file.iter_batches(batch_size=10000):  
        print(f"Loaded batch with: {batch.num_rows:,}")


def read_parquet_file_complete(input_file_path):
    parquet_file = pq.read_table(input_file_path,columns=['CLAIM_ID','CLAIM_AMOUNT'])
    print(f"Total Rows Read: {parquet_file.num_rows}")
    print(f"Total Columns read: {parquet_file.num_columns}")

def read_pandas_selective_column(input_file_path):
    file = pd.read_csv(input_file_path,usecols=['CLAIM_ID','CLAIM_AMOUNT'])
    print(f"Total Rows Read: {file.shape[0]}")
    print(f"Total Columns read: {file.shape[1]}")

# Comparing performance for readiing parquet file and csv file only two columns
start_time = time.perf_counter()
tracemalloc.start()
read_parquet_file_complete(output_path_complete)
_,peak = tracemalloc.get_traced_memory()
end_time = time.perf_counter()
execution_time = end_time - start_time
print(f"Execution time for reading Parquet File: {execution_time:.4f}")
print(f"Peak Memory in KIb for reading Parquet File: {peak/1024}")
tracemalloc.stop()


start_time = time.perf_counter()
tracemalloc.start()
read_pandas_selective_column(file_path)
_,peak = tracemalloc.get_traced_memory()
end_time = time.perf_counter()
execution_time = end_time - start_time
print(f"Execution time for reading csv File: {execution_time:.4f}")
print(f"Peak Memory in KIb for reading csv File: {peak/1024}")
tracemalloc.stop()


# rows_processed = csv_to_parquet_convertor(file_path,output_path,output_path_complete,schema)
# read_parquet_file(output_path)



