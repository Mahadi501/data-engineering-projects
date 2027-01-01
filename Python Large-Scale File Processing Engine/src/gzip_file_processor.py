import gzip
import shutil
from pathlib import Path
import time
import tracemalloc
import os
import hashlib


root_folder = Path(__file__).parent.parent.resolve()
file_path = root_folder / "data" / "input" / "large_file.csv"
incorrect_file_path = root_folder / "data" / "input" / "claims.csv"
output_file_partial = root_folder / "data" / "output" / "large_csv_compressed_partial.csv.gz"
output_file_complete = root_folder / "data" / "output" / "large_csv_compressed_complete.csv.gz" 
chunk_size = 1024 * 1024
file_path_decompressed_complete = root_folder / "data" / "output" / "large_file_decompressed.csv"
file_path_decompressed_partial = root_folder / "data" / "output" / "large_file_decompressed_partial.csv"


def calculate_sha256(file_path):
    sha256 = hashlib.sha256()
    with open(file_path,mode='rb') as input:
        while chunk := input.read(1024 * 1024):
            sha256.update(chunk)

    return sha256.hexdigest()      


def gzipfile_compression(input_file_path,output_file_partial,output_file_complete,chunk_size):

    if not input_file_path.exists():
        raise FileNotFoundError
    
    elif not input_file_path.is_file():
        raise IsADirectoryError
    
    elif (input_file_path.stat().st_size)  == 0:
        raise ValueError

    else: 
        try:
            expected_bytes = os.path.getsize(input_file_path)
            with open(input_file_path,mode='rb') as input_file:
                with gzip.open(output_file_partial,mode ='wb') as compressed:
                    shutil.copyfileobj(input_file,compressed,length = chunk_size)  

                total_bytes_read = input_file.tell()   

            if expected_bytes ==   total_bytes_read:
               os.replace(output_file_partial,output_file_complete) 
            else: 
                raise ValueError(
                    f"Total Bytes Read {expected_bytes},"
                    f"Total Bytes Compressed {total_bytes_read}"
                )     

        finally:
            if os.path.exists(output_file_partial):
                os.remove(output_file_partial)     

def gzipfile_decompression(input_file_path,output_file_partial,output_file_complete,chunk_size,expected_hash):

    if not input_file_path.exists():
        raise FileNotFoundError
    
    elif not input_file_path.is_file():
        raise IsADirectoryError
    
    elif (input_file_path.stat().st_size)  == 0:
        raise ValueError

    else: 
        try:
            with gzip.open(input_file_path,mode = 'rb') as input:
                with open(output_file_partial,mode= 'wb') as output:

                    shutil.copyfileobj(input,output,length = chunk_size)

            decompressed_file_hash =  calculate_sha256(output_file_partial)
            if decompressed_file_hash == expected_hash:
                os.replace(output_file_partial,output_file_complete)
            else: 
                raise ValueError(f"Failed - Decompression Hash {decompressed_file_hash}," 
                        f"Original File has: {expected_hash}")  
        finally: 
            if os.path.exists(output_file_partial):
                os.remove(output_file_partial)

# Compression Statisics
# start_time = time.perf_counter()
# tracemalloc.start()
# gzipfile_compression(file_path,output_file_partial,output_file_complete,chunk_size)
# _,peak = tracemalloc.get_traced_memory()
# end_time = time.perf_counter()
# tracemalloc.stop()
# execution_time = end_time - start_time

# print(f"Orginal File Size: {(os.path.getsize(file_path))/ (1024*1024)}")
# print(f"Compressed File Size: {(os.path.getsize(output_file_complete))/ (1024 * 1024)}")
# print(f"Compression Time: {execution_time:.4f}")
# print(f"Peak Memory in KiB: {peak /1024}")


expected_hash = calculate_sha256(incorrect_file_path)
#Decompression Statistics
start_time = time.perf_counter()
tracemalloc.start()
gzipfile_decompression(output_file_complete,file_path_decompressed_partial,file_path_decompressed_complete,chunk_size,expected_hash)
_,peak = tracemalloc.get_traced_memory()
end_time = time.perf_counter()
tracemalloc.stop()
execution_time = end_time - start_time
print(f"Orginal File Size: {(os.path.getsize(file_path))/ (1024*1024)}")
print(f"Decompressed File Size: {(os.path.getsize(file_path_decompressed_complete))/ (1024 * 1024)}")
print(f"Compression Time: {execution_time:.4f}")
print(f"Peak Memory in KiB: {peak /1024}")

