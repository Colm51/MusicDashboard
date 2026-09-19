import pandas as pd

input_file = "/Users/aidancarter/Desktop/CodexSandbox/MusicDashboard/Songs_Playlists.xlsx"
output_file = "/Users/aidancarter/Desktop/CodexSandbox/MusicDashboard/Songs_Playlists_with_Composer_Classical.xlsx"

df = pd.read_excel(input_file)

df["Composer_Classical"] = df["Song"].astype(str).str.extract(
    r"^([A-Za-zÀ-ÿ'-]+):",
    expand=False
)

df.to_excel(output_file, index=False)

print(f"Created: {output_file}")
print(f"Rows with Composer_Classical: {df['Composer_Classical'].notna().sum()}")