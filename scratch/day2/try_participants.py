from autocertify.core.participants import load_participants, prepare_rows, validate_participants

df = load_participants("samples/participants_with_issues.csv")

print("=== ISSUES ===")
for issue in validate_participants(df):
    print(issue.row, issue.level, issue.code, "|", issue.message)

print("\n=== FILES THAT WILL BE MADE ===")
for row in prepare_rows(df):
    print(row["source_row"], row["name"], "->", row["file_base"])
