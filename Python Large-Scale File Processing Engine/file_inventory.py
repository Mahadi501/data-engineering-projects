from pathlib import Path
import pandas as pd
from datetime import datetime

project_directory = Path(__file__).resolve().parent
data_directory = project_directory / "data" / "input"

def create_file_inventory(data_directory):
    """
    Create an output csv file containing file inventory for the specified data directory.

    Args:
        data_directory (Path): The path to the data directory.
        """
    if not data_directory.exists():
        raise FileNotFoundError(f"The specified data directory '{data_directory}' does not exist.")
    else:
        file_inventory = {"COMPLETE_PATH":[], "FILE_NAME":[], "FILE_EXTENSION":[], "FILE_SIZE":[], "CREATION_DT":[], "LAST_MODIFIED_DT":[]}

        for file_path in data_directory.iterdir():
            file_inventory["COMPLETE_PATH"].append(file_path)
            file_inventory["FILE_NAME"].append(file_path.name)
            file_inventory["FILE_EXTENSION"].append(file_path.suffix)
            file_inventory["FILE_SIZE"].append(str(file_path.stat().st_size) + " bytes")

            # converting creation time stat into a date time format 
            creation_date = datetime.fromtimestamp(file_path.stat().st_ctime)
            file_inventory["CREATION_DT"].append(creation_date)

            # converting last modified time stat into a date time format 
            last_modified_date = datetime.fromtimestamp(file_path.stat().st_mtime)
            file_inventory["LAST_MODIFIED_DT"].append(last_modified_date)  
        
        file_invenstory_df = pd.DataFrame(file_inventory)

        if file_invenstory_df.shape[0] == 0:
            print(f"No files found in the specified data directory '{data_directory}'.")
  
        else: 
            file_invenstory_df.to_csv(project_directory / "data" / "output" / "file_inventory.csv", index=False, 
                            columns=["COMPLETE_PATH", "FILE_NAME", "FILE_EXTENSION", "FILE_SIZE", "CREATION_DT", "LAST_MODIFIED_DT"]) 
        
create_file_inventory(data_directory)



