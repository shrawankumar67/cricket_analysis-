import pandas as pd

# Load CSV
df = pd.read_csv(
    r'D:\crIcket_analysisproject\final-programs\matches.csv'
)

df.to_json('matches.json', orient='records', indent=4)