import zipfile
from zipfile import ZipFile
from pathlib import Path
import time
import tracemalloc
import hashlib
import os
import shutil
import json
import tempfile
from datetime import datetime
from pathlib import PurePosixPath

root_directory = Path(__file__).parent.parent.resolve()
file_directory = root_directory / "data" / "input"
output_file_complete = root_directory / "data" / "output" / "csv_archive.zip"
batch_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
unzip_location = root_directory / "data" / "output" / "cmplt_unzip_files"
batch_destination = unzip_location / f"batch_{batch_id}"
manifest_json_file = file_directory / "manifest.json"
max_allowed_unzip = 500 * 1024 * 1024
max_compression_ratio = 100.0 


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
# creating sha-256 hash manifest for the input files
check_sum_manifest = {}
for file in file_path_list:
    check_sum_manifest[file.name] = calculate_sha256(file)

# creating hash manifest file
with open(manifest_json_file,mode = "w") as json_writer:
    json_writer.write(json.dumps(check_sum_manifest))

# Added manifest file into the list of files to be zipped
file_path_list.append(file_directory / "manifest.json")
    


compressed_filesize = create_zip_archive(file_path_list,output_file_complete)
print(f"Zipped file compressed size: {compressed_filesize}")


# Function to unzip a zipped file, validates before unzipping using hash check and CRC(using testzip) checks
def unzip_file(input_zip_file,batch_destination,max_allowed_unzip,max_compression_ratio):
    if not input_zip_file.exists():
        raise FileNotFoundError
    
    elif not input_zip_file.is_file():
        raise IsADirectoryError
    
    else: 
        with zipfile.ZipFile(input_zip_file,mode= 'r') as myzip:
            files_unzipped_manifest = {}
            

            entries = [info for info in myzip.infolist() if not info.is_dir()]
            total_uncompressed_size = sum([info.file_size for info in entries])
            file_list = [info.filename for info in entries] 

            if len(file_list) != len(set(file_list)):
                raise ValueError(f"Duplicate File names detected")

            if total_uncompressed_size > max_allowed_unzip * 2:
                raise ValueError(f"Memory Limit Exceeded!- {total_uncompressed_size}")            

            for info in entries:

                if info.file_size > max_allowed_unzip:
                    raise ValueError("Exceeded Allowed Unzip File Size")
                
                if info.compress_size > 0 and (info.file_size / info.compress_size) > max_compression_ratio:
                    raise ValueError(f"Suspicious Compression on {info.filename}")
            

                if (info.file_size > 0 and info.compress_size == 0):
                    raise ValueError(f"Invalid compressed Size - {info.filename}")

                archive_path = PurePosixPath(info.filename)
                if archive_path.is_absolute():
                    raise ValueError(f"Absolute path not allowed- {archive_path}")
                
                if "\\" in info.filename:
                    raise ValueError(f"Invalid path - {info.filename}") 
                
                if ".." in archive_path.parts:
                    raise ValueError(f"Zip Slip detected - {info.filename}") 

                
            test_zip = myzip.testzip()
            if test_zip is not None:
                raise zipfile.BadZipFile(f"Corrupted File in Archive {test_zip}")
            

            if "manifest.json" not in file_list:
                raise ValueError("Missing manifest.json in zip archive")

            

            batch_destination.parent.mkdir(parents = True,exist_ok = True)
            with tempfile.TemporaryDirectory(dir = batch_destination.parent) as temp_dir:
                temp_path = Path(temp_dir)
                for file in file_list:
                    myzip.extract(file,temp_path)

                for unzipped_file in temp_path.rglob("*"):

                    if not unzipped_file.is_file():
                        pass

                    elif unzipped_file.name.lower() == "manifest.json":
                        with open(unzipped_file,mode="r") as reader:
                            check_sum_manifest = json.load(reader)

                    else:
                        files_unzipped_manifest[unzipped_file.name] = calculate_sha256(unzipped_file)
            
                if  files_unzipped_manifest ==  check_sum_manifest:
                    if not batch_destination.exists():
                        temp_path.rename(batch_destination)
                    else: 
                        raise FileExistsError(f"Batch Already Exists: {batch_destination}")    

                else: 
                    raise ValueError("SHA-256 verification failed - extracted file do not match manifest.json file")    


unzip_file(output_file_complete,batch_destination,max_allowed_unzip,max_compression_ratio)                



    







