import zipfile
from zipfile import ZipFile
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


def calculate_sha256(file_path):
    sha256 = hashlib.sha256()
    with open(file_path,mode='rb') as input:
        while chunk := input.read(1024 * 1024):
            sha256.update(chunk)

    return sha256.hexdigest()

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

# creating sha-256 hash manifest for the input files
check_sum_manifest = {}
for file in file_path_list:
    check_sum_manifest[file.name] = calculate_sha256(file)


# Function to unzip a zipped file, validates before unzipping using hash check and CRC(using testzip) checks
def unzip_file(input_zip_file,unzip_location,check_sum_manifest):
    if not input_zip_file.exists():
        raise FileNotFoundError
    
    elif not input_zip_file.is_file():
        raise IsADirectoryError
    
    else: 
        with zipfile.ZipFile(input_zip_file,mode= 'r') as myzip:
            files_unzipped_manifest = {}
            test_zip = myzip.testzip()

            if test_zip is not None:
                raise zipfile.BadZipFile(f"Corrupted File in Archive {test_zip}")
            
            else: 
                file_list = [name for name in myzip.namelist() if not name.endswith("/")]
                try:
                    for file in file_list:
                        myzip.extract(file,unzip_location)


                    for unzipped_file in unzip_location.rglob("*"):
                        if not unzipped_file.is_file():
                            pass
                        else:
                            files_unzipped_manifest[unzipped_file.name] = calculate_sha256(unzipped_file)

                    if  files_unzipped_manifest !=  check_sum_manifest:
                        raise 

                except Exception: 
                    shutil.rmtree(unzip_location,ignore_errors=True)
                    raise

unzip_file(output_file_complete,unzip_location,check_sum_manifest)                



    







