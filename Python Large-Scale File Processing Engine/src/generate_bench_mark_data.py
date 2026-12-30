import csv
from pathlib import Path

parent_directory = Path(__file__).parent.parent.resolve()
data_directory = parent_directory / "data" / "benchmark_input"

for iter in range(1000):
    file_name = f"test_file_{iter}.csv"
    file_path = data_directory / file_name

    # Create the file and write some content to it
    with open(file_path, 'w',encoding = "utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["COLUMN1", "COLUMN2", "COLUMN3", "COLUMN4", "COLUMN5"])
        writer.writerow(["John", "Doe", 55, 43.324, "10/12/2023"])
        writer.writerow(["Pikachu", "Doe", 56, 43.324, "10/12/2014"])
        writer.writerow(["Sasha", "Doe", 56, 43.524, "10/12/2014"])
        writer.writerow(["Robert", "Doe", 66, 43.324, "10/12/2014"])
        writer.writerow(["Sam", "Doe", 56, 43.324, "23/12/2014"])

print("Benchmark data generation completed.")        

