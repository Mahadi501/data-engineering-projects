from pathlib import Path
from datetime import datetime
import csv
import os
project_directory = Path(__file__).resolve().parent
data_directory = project_directory / "data" / "input"
process_log_file = project_directory / "data" / "output" / "process_log.csv"
file_inventory_file = project_directory / "data" / "output" / "file_inventory.csv"

        
def create_file_inventory(data_directory):
    """
    Create an output csv file containing file inventory for the specified data directory.

    Args:
        data_directory (Path): The path to the data directory.
        """
    if not data_directory.exists():
        raise FileNotFoundError(f"The specified data directory '{data_directory}' does not exist.")

    with open(file_inventory_file, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["COMPLETE_PATH", "FILE_NAME", "FILE_EXTENSION", "FILE_SIZE", "CREATION_DT", "LAST_MODIFIED_DT"])

    with open(process_log_file, 'w', newline='') as csvfile:
        process_writer = csv.writer(csvfile)
        process_writer.writerow(["FILE_NAME", "STATUS"])    

    for file_path in data_directory.iterdir():
        if not file_path.is_file():
            continue  # Skip directories and non-file entries

        try:
            with open(file_path, 'rb') as file:
                pass
            
        except Exception as e:
            with open(process_log_file, 'a', newline='') as process_log: 
                writer = csv.writer(process_log) 
                writer.writerow([file_path.name,'Failed'])
            continue  # Skip this file and continue with the next one
 
        with open(process_log_file, 'a', newline='') as process_log: 
            writer = csv.writer(process_log) 
            writer.writerow([file_path.name,'Success'])


        # converting creation time stat into a date time format 
        creation_date = datetime.fromtimestamp(file_path.stat().st_birthtime)

        # converting last modified time stat into a date time format 
        last_modified_date = datetime.fromtimestamp(file_path.stat().st_mtime)

        with open(file_inventory_file, 'a', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([file_path, file_path.name, file_path.suffix, file_path.stat().st_size, creation_date, last_modified_date])

        

        
create_file_inventory(data_directory)




