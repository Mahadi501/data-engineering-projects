import zipfile
from pathlib import Path
import time
import tracemalloc
import hashlib
import os
import shutil

root_directory = Path(__file__).parent.parent.resolve()
file_directory = root_directory / "data" / "input"
output_file_complete = root_directory / "data" / "output" / "csv_archive.zip"
unzip_location = root_directory / "data" / "output" / "cmplt_unzip_files"


import os
import zipfile
from pathlib import Path

def create_zip_archive(input_directory_list, output_file_complete):

    for input_file_path in input_directory_list:
        if not input_file_path.exists():
            raise FileNotFoundError(f"File not found: {input_file_path}")
        
        if not input_file_path.is_file():
            raise IsADirectoryError(f"Expected a file, got a directory: {input_file_path}")

    try:
        with zipfile.ZipFile(output_file_complete, mode='w', compression=zipfile.ZIP_DEFLATED) as output_zip:
            for input_file_path in input_directory_list:
                output_zip.write(input_file_path, arcname=input_file_path.name)

        compressed_filesize = output_file_complete.stat().st_size / (1024 * 1024)
        return compressed_filesize

    except Exception:
        output_file_complete.unlink(missing_ok=True)
        raise
       


file_path_list = [file_directory / "claims.csv",file_directory / "employers.csv"]
compressed_filesize = create_zip_archive(file_path_list,output_file_complete)
print(f"Zipped file compressed size: {compressed_filesize}")


def unzip_file(input_zip_file,unzip_location):
    if not input_zip_file.exists():
        raise FileNotFoundError
    
    elif not input_zip_file.is_file():
        raise IsADirectoryError
    
    else: 
        with zipfile.ZipFile(output_file_complete,mode= 'r') as myzip:
            file_list = [name for name in myzip.namelist() if not name.endswith("/")]
            try:
                for file in file_list:
                    myzip.extract(file,unzip_location)
            except Exception: 
                shutil.rmtree(unzip_location,ignore_errors=True)
                raise Exception

unzip_file(output_file_complete,unzip_location)                



    







