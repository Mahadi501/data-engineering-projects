import gzip
import shutil
from pathlib import Path
import time
import tracemalloc
import os


root_folder = Path(__file__).parent.parent.resolve()
file_path = root_folder / "data" / "input" / "large_file.csv"
output_file_partial = root_folder / "data" / "output" / "large_csv_compressed_partial.csv.gz"
output_file_complete = root_folder / "data" / "output" / "large_csv_compressed_complete.csv.gz" 
chunk_size = 1024 * 1024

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

        except (ValueError,TypeError,KeyError) as e:
            raise e             

start_time = time.perf_counter()
tracemalloc.start()
gzipfile_compression(file_path,output_file_partial,output_file_complete,chunk_size)
_,peak = tracemalloc.get_traced_memory()
end_time = time.perf_counter()
tracemalloc.stop()
execution_time = end_time - start_time

print(f"Orginal File Size: {(os.path.getsize(file_path))/ (1024*1024)}")
print(f"Compressed File Size: {(os.path.getsize(output_file_complete))/ (1024 * 1024)}")
print(f"Compression Time: {execution_time:.4f}")
print(f"Peak Memory in KiB: {peak /1024}")


