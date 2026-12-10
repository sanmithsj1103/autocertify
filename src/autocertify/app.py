"""The Gradio web interface. It only collects input and shows output; the work is done by core."""

import logging
from pathlib import Path

import gradio as gr
from PIL import Image

from autocertify.core.converters import ConverterUnavailable
from autocertify.core.engines import EngineError, FallbackEngine, PythonEngine, UiPathEngine
from autocertify.core.pipeline import FORMATS, ValidationFailed, check_inputs, run_job
from autocertify.core.reporting import format_blocking, format_issues, format_result, result_rows
from autocertify.core.templates.image_template import (
    ImageSettings,
    TextField,
    is_image,
    preview_placement,
)

logger = logging.getLogger(__name__)

TEMPLATE_TYPES = [".docx", ".pptx", ".png", ".jpg", ".jpeg"]
FONTS = ["Calibri", "Arial", "Georgia", "Times New Roman", "Verdana", "Segoe UI", "Courier New"]
FRIENDLY_ERRORS = (
    ValidationFailed, EngineError, ConverterUnavailable, ValueError, FileNotFoundError,
)

HELLO = (
    "Hi! I'm AutoCertify. Upload a certificate template (.docx, .pptx or a picture) and a "
    "participant list (.csv or .xlsx), then press **Validate**, **Dry run** and **Generate all**."
)


# ---------------------------------------------------------------- small helpers
def file_path(value):
    """Gradio gives a path string, a dict, or an object, depending on its version."""
    if not value:
        return None
    if isinstance(value, (str, Path)):
        return str(value)
    if isinstance(value, dict):
        return value.get("path") or value.get("name")
    return getattr(value, "path", None) or getattr(value, "name", None)


def make_engine(name, prefill=False, fallback=True):
    """Build the engine the user picked."""
    if name == "UiPath":
        engine = UiPathEngine(prefill=prefill)
        return FallbackEngine(engine, PythonEngine()) if fallback else engine
    return PythonEngine()


def image_settings(x_pct, y_pct, size, color, bold, font):
    return ImageSettings([TextField(
        text="{{NAME}}", x=x_pct / 100, y=y_pct / 100, size=size, color=color, bold=bold, font=font,
    )])


def say(history, user, assistant):
    return [*(history or []), {"role": "user", "content": user},
            {"role": "assistant", "content": assistant}]


def missing_input_message(template, participants):
    if not template:
        return "Please upload a certificate template first."
    if not participants:
        return "Please upload the participant list (.csv or .xlsx) first."
    return None


# ------------------------------------------------------------------- handlers
def on_template_change(template):
    """Show the image-placement tools only for picture templates."""
    path = file_path(template)
    if not path or not is_image(path):
        return gr.update(visible=False), None
    return gr.update(visible=True), preview_placement(path, ImageSettings())


def on_placement_change(template, x_pct, y_pct, size, color, bold, font):
    path = file_path(template)
    if not path or not is_image(path):
        return None
    return preview_placement(path, image_settings(x_pct, y_pct, size, color, bold, font))


def on_click(template, size, color, bold, font, evt: gr.SelectData):
    """The user clicked on the picture: remember where, as percentages of its size."""
    path = file_path(template)
    with Image.open(path) as image:
        width, height = image.size
    x_pct = round(min(100, max(0, evt.index[0] / width * 100)), 1)
    y_pct = round(min(100, max(0, evt.index[1] / height * 100)), 1)
    shown = preview_placement(path, image_settings(x_pct, y_pct, size, color, bold, font))
    return x_pct, y_pct, shown


def on_validate(template, participants, x_pct, y_pct, size, color, bold, font, history):
    problem = missing_input_message(template, participants)
    if problem:
        return say(history, "Validate", problem)
    settings = image_settings(x_pct, y_pct, size, color, bold, font)
    try:
        rows, issues = check_inputs(file_path(template), file_path(participants), settings)
        reply = format_issues(issues, len(rows))
    except ValidationFailed as error:
        reply = format_blocking(error.issues)
    except FRIENDLY_ERRORS as error:
        reply = f"I couldn't check the files: {error}"
    except Exception as error:  # a bug: say so, and keep the details in the log
        logger.exception("Unexpected error while validating")
        reply = f"Something unexpected went wrong: {error}"
    return say(history, "Validate", reply)


def _run(dry_run, template, participants, fmt, engine_name, prefill, fallback,
         x_pct, y_pct, size, color, bold, font, history):
    """Shared by Dry run and Generate. Returns (history, preview, table, zip)."""
    label = "Dry run" if dry_run else f"Generate all as {fmt}"
    problem = missing_input_message(template, participants)
    if problem:
        return say(history, label, problem), None, [], None
    try:
        result = run_job(
            file_path(template), file_path(participants),
            fmt=fmt.lower(), engine=make_engine(engine_name, prefill, fallback),
            dry_run=dry_run,
            image_settings=image_settings(x_pct, y_pct, size, color, bold, font),
        )
    except ValidationFailed as error:
        return say(history, label, format_blocking(error.issues)), None, [], None
    except FRIENDLY_ERRORS as error:
        return say(history, label, f"That didn't work: {error}"), None, [], None
    except Exception as error:
        logger.exception("Unexpected error while generating")
        return say(history, label, f"Something unexpected went wrong: {error}"), None, [], None

    reply = format_result(result, dry_run)
    if dry_run and result.preview:
        reply += "\nThe preview is on the right. If it looks right, press **Generate all**."
    elif result.zip_path:
        reply += "\nYour ZIP is ready to download on the right (the preview shows the first one)."
    return (
        say(history, label, reply),
        str(result.preview) if result.preview else None,
        result_rows(result),
        str(result.zip_path) if result.zip_path else None,
    )


def on_dry_run(*args):
    history, preview, table, _zip = _run(True, *args)
    return history, preview, table, None


def on_generate(*args):
    return _run(False, *args)


# ------------------------------------------------------------------------ layout
def build_app():
    with gr.Blocks(title="AutoCertify") as demo:
        gr.Markdown("# AutoCertify\nBulk certificates from a template and a participant list.")
        with gr.Row():
            with gr.Column(scale=4):
                template = gr.File(label="Certificate template (.docx, .pptx, .png, .jpg)",
                                   file_types=TEMPLATE_TYPES, type="filepath")
                participants = gr.File(label="Participants (.csv, .xlsx) with a Name column",
                                       file_types=[".csv", ".xlsx"], type="filepath")
                with gr.Row():
                    fmt = gr.Radio([f.upper() for f in FORMATS], value="PDF", label="Output format")
                    engine = gr.Radio(["Python", "UiPath"], value="Python", label="Engine")
                with gr.Accordion("UiPath options", open=False):
                    prefill = gr.Checkbox(
                        False, label="Let Python fill the template; the robot only makes PDFs")
                    fallback = gr.Checkbox(
                        True, label="If the robot can't run, use the Python engine instead")
                with gr.Group(visible=False) as image_tools:
                    gr.Markdown(
                        "**Picture template:** click where the name goes (or use the sliders).")
                    placement = gr.Image(label="Name position", type="pil", interactive=False)
                    with gr.Row():
                        x_pct = gr.Slider(0, 100, 50, step=0.5, label="Across (%)")
                        y_pct = gr.Slider(0, 100, 50, step=0.5, label="Down (%)")
                    with gr.Row():
                        size = gr.Slider(10, 120, 44, step=1, label="Font size")
                        color = gr.ColorPicker("#1F3864", label="Colour")
                    with gr.Row():
                        font = gr.Dropdown(
                            FONTS, value="Calibri", allow_custom_value=True, label="Font")
                        bold = gr.Checkbox(True, label="Bold")
                with gr.Row():
                    validate_btn = gr.Button("Validate")
                    dry_btn = gr.Button("Dry run")
                    generate_btn = gr.Button("Generate all", variant="primary")
            with gr.Column(scale=5):
                try:
                    chat = gr.Chatbot(type="messages", height=380, label="AutoCertify")
                except TypeError:  # newer Gradio always uses the 'messages' format
                    chat = gr.Chatbot(height=380, label="AutoCertify")
                preview = gr.Image(label="Preview", type="filepath", interactive=False)
                table = gr.Dataframe(headers=["Name", "Status", "Details"], label="Results",
                                     interactive=False, wrap=True)
                zip_file = gr.File(label="Download ZIP", interactive=False)

        look = [x_pct, y_pct, size, color, bold, font]
        files = [template, participants]
        run_inputs = [*files, fmt, engine, prefill, fallback, *look, chat]

        template.change(on_template_change, [template], [image_tools, placement], api_name=False)
        placement.select(on_click, [template, size, color, bold, font], [x_pct, y_pct, placement],
                         api_name=False)
        for control in look:
            control.change(on_placement_change, [template, *look], [placement], api_name=False)
        validate_btn.click(on_validate, [*files, *look, chat], [chat], api_name="validate")
        dry_btn.click(on_dry_run, run_inputs, [chat, preview, table, zip_file], api_name="dry_run")
        generate_btn.click(on_generate, run_inputs, [chat, preview, table, zip_file],
                           api_name="generate")
        demo.load(lambda: [{"role": "assistant", "content": HELLO}], outputs=[chat], api_name=False)
    return demo


def launch(port=7860, open_browser=True, jobs_dir="jobs"):
    allowed = [str(Path(jobs_dir).resolve())]
    build_app().launch(server_port=port, inbrowser=open_browser, allowed_paths=allowed)
