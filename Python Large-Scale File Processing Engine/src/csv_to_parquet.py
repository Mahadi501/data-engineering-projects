import pyarrow as pa
import pyarrow.csv as pv
import pyarrow.parquet as pq
from pathlib import Path

root_directory = Path(__file__).parent.parent.resolve()
file_path = root_directory / "data" / "input" / "large_file.csv"
output_path = root_directory / "data" / "output" / "large_file.parquet"

# Parquet Schema
schema = pa.schema([
        pa.field('CLAIM_ID',pa.int64()),
        pa.field('EMPLOYER_ID',pa.int64()),
        pa.field('CLAIM_DATE',pa.date32()),
        pa.field('CLAIM_AMOUNT',pa.decimal128(12,2)),
        pa.field('CLAIM_STATUS',pa.string()),
        pa.field('STATE',pa.string())
])


def csv_to_parquet_convertor(input_file_path,output_file_path,schema):
    rows_processed = 0
    if not input_file_path.exists():
        print(f"File Path does not exists: {input_file_path}")
    elif not input_file_path.is_file():
        print(f"File path is not a file: {input_file_path}") 

    elif (input_file_path.stat().st_size)  == 0:
        print(f"Empty File: {input_file_path}") 

    else: 
        # read the csv file using pyarrow
        convert_options = pv.ConvertOptions(column_types = schema)
        read_options = pv.ReadOptions(block_size = 10_485_760) # 10mb per chunk
        with pv.open_csv(input_file_path,convert_options = convert_options,read_options =read_options) as reader:
            with pq.ParquetWriter(output_file_path,schema=schema,compression='snappy') as writer: 
                for i,batch in enumerate(reader,start=1):
                    rows_processed += batch.num_rows
                    # print(f"Batch Number {i} and rows written are: {batch.num_rows}")
                    writer.write_batch(batch)
        print(f"Total Rows Processed: {rows_processed}")            

# Quick check to see how to read in batches 
def read_parquet_file(input_file_path):
    parquet_file = pq.ParquetFile(input_file_path)
    for batch in parquet_file.iter_batches(batch_size=10000):  
        print(f"Loaded batch with: {batch.num_rows:,}")



csv_to_parquet_convertor(file_path,output_path,schema)
# read_parquet_file(output_path)



