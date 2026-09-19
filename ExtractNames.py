import pandas as pd

input_file = "/Users/aidancarter/Desktop/CodexSandbox/MusicDashboard/Songs_Playlists.xlsx"
output_file = "/Users/aidancarter/Desktop/CodexSandbox/MusicDashboard/Songs_With_Colon_Prefix.xlsx"

df = pd.read_excel(input_file)

# Find songs where Song starts with one word followed by a colon
mask = df["Song"].astype(str).str.match(r"^[A-Za-zÀ-ÿ'-]+:")

matches = df.loc[mask].copy()

# Extract the word before the colon
matches["Song_Prefix"] = matches["Song"].str.extract(
    r"^([A-Za-zÀ-ÿ'-]+):",
    expand=False
)

# Create summary table
summary = (
    matches["Song_Prefix"]
    .value_counts()
    .rename_axis("Song_Prefix")
    .reset_index(name="Count")
)

# Write both detailed matches and summary to one Excel workbook
with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    matches.to_excel(writer, sheet_name="Matching Songs", index=False)
    summary.to_excel(writer, sheet_name="Prefix Summary", index=False)

print(f"Created: {output_file}")
print(f"Matching songs: {len(matches)}")
print(f"Unique prefixes: {len(summary)}")