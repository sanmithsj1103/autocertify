"""Image templates (PNG/JPG).

A picture has no text to replace, so the user says where the name goes. We turn the picture
into a one-slide PowerPoint (picture as background, a {{NAME}} text box on top). From then on
it is an ordinary .pptx template, so both engines handle it without knowing it was an image.
"""

import json
import re
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg")
SLIDE_WIDTH_INCHES = 13.333  # font sizes in the settings are points on a slide this wide
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
FONT_FILES = ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf")


def normalize_color(value):
    """Accept '#1f3864', 'rgb(31, 56, 100)' or 'rgba(31, 56, 100, 1)'; return '#1F3864'."""
    text = str(value).strip()
    if HEX_COLOR.match(text):
        return text.upper()
    numbers = re.findall(r"[\d.]+", text) if text.lower().startswith("rgb") else []
    if len(numbers) >= 3:
        red, green, blue = (max(0, min(255, round(float(n)))) for n in numbers[:3])
        return f"#{red:02X}{green:02X}{blue:02X}"
    raise ValueError(f"'{value}' is not a colour like #1F3864")


@dataclass
class TextField:
    text: str = "{{NAME}}"
    x: float = 0.5  # centre of the text, as a fraction of the width (0 = left edge, 1 = right)
    y: float = 0.5  # centre of the text, as a fraction of the height (0 = top, 1 = bottom)
    size: float = 40  # points, on a slide 13.33 inches wide
    color: str = "#000000"
    bold: bool = True
    font: str = "Calibri"
    width: float = 0.8  # width of the text box, as a fraction of the image width

    def __post_init__(self):
        self.x = min(1.0, max(0.0, float(self.x)))
        self.y = min(1.0, max(0.0, float(self.y)))
        self.size = float(self.size)
        if self.size <= 0:
            raise ValueError("Font size must be greater than zero")
        self.width = min(1.0, max(0.05, float(self.width)))
        self.color = normalize_color(self.color)


@dataclass
class ImageSettings:
    fields: list = field(default_factory=lambda: [TextField()])

    def to_dict(self):
        return {"version": 1, "fields": [asdict(f) for f in self.fields]}

    @classmethod
    def from_dict(cls, data):
        fields = [TextField(**item) for item in data.get("fields", [])]
        if not fields:
            raise ValueError("The image settings need at least one text field")
        return cls(fields)


def save_settings(settings, path):
    Path(path).write_text(json.dumps(settings.to_dict(), indent=2), encoding="utf-8")


def load_settings(path):
    return ImageSettings.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def coerce_settings(value):
    """Accept None, ImageSettings, a dict, or a path to a JSON file."""
    if value is None:
        return ImageSettings()
    if isinstance(value, ImageSettings):
        return value
    if isinstance(value, dict):
        return ImageSettings.from_dict(value)
    return load_settings(value)


def is_image(path):
    return Path(path).suffix.lower() in IMAGE_SUFFIXES


def image_to_pptx(image_path, settings, out_path):
    """Build a one-slide PowerPoint: the picture fills the slide, text boxes sit on top."""
    try:
        with Image.open(image_path) as image:
            width, height = image.size
    except Exception:
        raise ValueError("The picture could not be read. Is it a valid PNG or JPG file?") from None
    presentation = Presentation()
    presentation.slide_width = Inches(SLIDE_WIDTH_INCHES)
    presentation.slide_height = Emu(int(presentation.slide_width * height / width))
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])  # blank layout
    slide_width, slide_height = presentation.slide_width, presentation.slide_height
    slide.shapes.add_picture(str(image_path), 0, 0, slide_width, slide_height)

    for item in coerce_settings(settings).fields:
        box_width = int(presentation.slide_width * item.width)
        box_height = int(Pt(item.size) * 1.8)
        left = int(presentation.slide_width * item.x - box_width / 2)
        top = int(presentation.slide_height * item.y - box_height / 2)
        frame = slide.shapes.add_textbox(left, top, box_width, box_height).text_frame
        frame.word_wrap = True
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        paragraph = frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        run = paragraph.add_run()
        run.text = item.text
        run.font.size = Pt(item.size)
        run.font.bold = item.bold
        run.font.name = item.font
        run.font.color.rgb = RGBColor.from_string(item.color[1:])
    presentation.save(str(out_path))


@contextmanager
def prepared_template(template_path, image_settings=None):
    """Yield a template path the rest of the program understands.

    Word and PowerPoint files are passed through. An image is converted to a temporary .pptx,
    which is deleted again when the block ends.
    """
    template_path = Path(template_path)
    if not is_image(template_path):
        yield template_path
        return
    with tempfile.TemporaryDirectory(prefix="autocertify_") as folder:
        converted = Path(folder) / "template.pptx"
        image_to_pptx(template_path, image_settings, converted)
        yield converted


def _preview_font(pixels):
    for name in FONT_FILES:
        try:
            return ImageFont.truetype(name, pixels)
        except OSError:
            continue
    return ImageFont.load_default(pixels)


def preview_placement(image_path, settings, sample_text="Participant Name"):
    """The image with a sample name drawn where the real one will go (an approximation)."""
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    width, height = image.size
    pixels_per_point = width / (SLIDE_WIDTH_INCHES * 72)
    for item in coerce_settings(settings).fields:
        cx, cy = item.x * width, item.y * height
        arm = max(12, width // 60)
        draw.line([(cx - arm, cy), (cx + arm, cy)], fill="#E53935", width=3)
        draw.line([(cx, cy - arm), (cx, cy + arm)], fill="#E53935", width=3)
        font = _preview_font(max(8, int(item.size * pixels_per_point)))
        text = sample_text if item.text.strip().upper() == "{{NAME}}" else item.text
        draw.text((cx, cy), text, fill=item.color, font=font, anchor="mm")
    return image
