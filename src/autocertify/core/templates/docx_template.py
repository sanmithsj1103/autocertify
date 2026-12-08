"""Word (.docx) templates."""

from docx import Document
from docx.oxml.ns import qn

from .base import Template, find_placeholders, replace_placeholders

W_P = qn("w:p")  # a paragraph
W_T = qn("w:t")  # a piece of text inside a run
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def _parts_to_search(doc):
    """The XML trees that can hold text: the body plus every header and footer."""
    parts = [doc.element.body]
    for section in doc.sections:
        for part in (
            section.header, section.footer,
            section.first_page_header, section.first_page_footer,
            section.even_page_header, section.even_page_footer,
        ):
            if not part.is_linked_to_previous:  # only look at headers/footers that really exist
                parts.append(part._element)
    return parts


def _own_text_nodes(paragraph):
    """The <w:t> nodes that belong to this paragraph, ignoring paragraphs nested inside it
    (a text box inside a paragraph contains paragraphs of its own)."""
    return [
        node for node in paragraph.iter(W_T)
        if next(node.iterancestors(W_P), None) is paragraph
    ]


def _paragraphs_with_text(doc):
    for part in _parts_to_search(doc):
        for paragraph in part.iter(W_P):
            nodes = _own_text_nodes(paragraph)
            if nodes:
                yield nodes, "".join(node.text or "" for node in nodes)


class DocxTemplate(Template):
    def placeholders(self):
        found = set()
        for _nodes, text in _paragraphs_with_text(Document(str(self.path))):
            found |= find_placeholders(text)
        return found

    def fill(self, values, out_path):
        doc = Document(str(self.path))
        for nodes, text in _paragraphs_with_text(doc):
            new_text = replace_placeholders(text, values)
            if new_text != text:
                # Word may have split the placeholder over several pieces ("{{NA" + "ME}}").
                # Put the whole new text in the first piece and empty the rest.
                nodes[0].text = new_text
                nodes[0].set(XML_SPACE, "preserve")
                for node in nodes[1:]:
                    node.text = ""
        doc.save(str(out_path))
