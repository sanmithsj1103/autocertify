from autocertify.core.templates import load_template

template = load_template("samples/template_basic.docx")
print("Placeholders found:", template.placeholders())

values = {"name": "Priya Nair", "role": "Winner", "event": "Hack 2026"}
template.fill(values, "scratch/day2/filled.docx")
print("Saved scratch/day2/filled.docx")
