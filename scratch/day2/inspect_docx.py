"""Show the text pieces ("runs") Word stored in each paragraph.

Usage: python inspect_docx.py file.docx
"""

import re
import sys
import zipfile

path = sys.argv[1]
with zipfile.ZipFile(path) as archive:
    names = archive.namelist()
    print("Files inside the .docx:", names)
    parts = ["word/document.xml"]
    parts += [n for n in names if n.startswith(("word/header", "word/footer"))]
    for part in parts:
        xml = archive.read(part).decode("utf-8")
        print(f"\n--- {part} ---")
        for paragraph in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
            pieces = re.findall(r"<w:t[^>]*>(.*?)</w:t>", paragraph, flags=re.S)
            if pieces:
                print(pieces)
