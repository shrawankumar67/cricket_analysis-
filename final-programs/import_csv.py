import pandas as pd
import os
from sqlalchemy import create_engine
engine = create_engine("mysql+pymysql://root:sql%4012345@localhost:3306/cricket_project")
print("Connection to MySQL database successful!")
folder_path = r"D:\crIcket_analysisproject\final-programs"
for file in os.listdir(folder_path):
    if file.endswith(".csv"):
        file_path = os.path.join(folder_path, file)
        
        df = pd.read_csv(file_path)
        
        # Create table name from file name
        table_name = file.replace(".csv", "").replace(" ", "_").lower()
        
        # Insert into MySQL (new table for each file)
        df.to_sql(table_name, con=engine, if_exists="replace", index=False)
        
        print(f"{file} → imported into table: {table_name}")

print("All CSV files imported into separate tables!")
select_query = "SELECT * FROM customers"
result = pd.read_sql(select_query, con=engine)
print(result)