"""The Gradio web interface. It only collects input and shows output; the work is done by core
and chat."""

import logging
from pathlib import Path

import gradio as gr
from PIL import Image

from autocertify.chat.commands import handle
from autocertify.chat.intents import GeminiParser
from autocertify.chat.session import Reply, Session
from autocertify.core.pipeline import FORMATS
from autocertify.core.templates.image_template import (
    ImageSettings,
    TextField,
    is_image,
    preview_placement,
)

logger = logging.getLogger(__name__)

TEMPLATE_TYPES = [".docx", ".pptx", ".png", ".jpg", ".jpeg"]
FONTS = ["Calibri", "Arial", "Georgia", "Times New Roman", "Verdana", "Segoe UI", "Courier New"]
ENGINE_LABELS = {"python": "Python", "uipath": "UiPath"}

HELLO = (
    "Hi! I'm AutoCertify. Upload a certificate template (.docx, .pptx or a picture) and a "
    "participant list (.csv or .xlsx). Then use the buttons or type a command, such as "
    "**validate**, **dry run**, **generate as png**, **download zip**, **send email** or "
    "**help**."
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


def image_settings(x_pct, y_pct, size, color, bold, font):
    return ImageSettings([TextField(
        text="{{NAME}}", x=x_pct / 100, y=y_pct / 100, size=size, color=color, bold=bold, font=font,
    )])


def sync(session, template, participants, fmt, engine, prefill, fallback, test_mode, subject,
         body, x_pct, y_pct, size, color, bold, font):
    """Copy what is on the screen into the session."""
    session.template = file_path(template)
    session.participants = file_path(participants)
    session.fmt = (fmt or "pdf").lower()
    session.engine = (engine or "python").lower()
    session.prefill, session.fallback, session.test_mode = prefill, fallback, test_mode
    session.subject, session.body = subject, body
    session.look = image_settings(x_pct, y_pct, size, color, bold, font)
    return session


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


def respond(text, history, session, *screen):
    """One message (typed, or sent by a button). `screen` = the values of the controls."""
    text = (text or "").strip()
    if not text:
        return history, session, gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), ""
    session = sync(session or Session(), *screen)
    try:
        reply = handle(session, text, llm=GeminiParser.from_env())
    except Exception as error:  # the chat layer already catches known problems
        logger.exception("Unexpected error")
        reply = Reply(f"Something unexpected went wrong: {error}")
    history = [*(history or []), {"role": "user", "content": text},
               {"role": "assistant", "content": reply.text}]
    return (
        history,
        session,
        reply.preview or gr.update(),
        reply.table if reply.table is not None else gr.update(),
        reply.zip_path or gr.update(),
        session.fmt.upper(),  # the chat may have changed these ("generate as png")
        ENGINE_LABELS[session.engine],
        "",
    )


# ------------------------------------------------------------------------ layout
def build_app():
    with gr.Blocks(title="AutoCertify") as demo:
        gr.Markdown("# AutoCertify\nBulk certificates from a template and a participant list.")
        session = gr.State(Session())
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
                with gr.Accordion("Email", open=False):
                    test_mode = gr.Checkbox(
                        True, label="Test mode: send 2 certificates to my own address only")
                    subject = gr.Textbox("Your certificate", label="Subject")
                    body = gr.Textbox(
                        "Dear {name},\n\nPlease find your certificate attached.\n\n"
                        "Regards,\n{sender}", lines=5, label="Message ({name} = the person's name)")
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
            with gr.Column(scale=5):
                try:
                    chat = gr.Chatbot(type="messages", height=340, label="AutoCertify")
                except TypeError:  # newer Gradio always uses the 'messages' format
                    chat = gr.Chatbot(height=340, label="AutoCertify")
                message = gr.Textbox(placeholder="Type a command, e.g. 'generate as png' or 'help'",
                                     show_label=False)
                with gr.Row():
                    buttons = {name: gr.Button(label, variant=kind) for name, label, kind in (
                        ("validate", "Validate", "secondary"), ("dry run", "Dry run", "secondary"),
                        ("generate", "Generate all", "primary"),
                        ("download zip", "ZIP", "secondary"),
                        ("send email", "Send emails", "secondary"))}
                preview = gr.Image(label="Preview", type="filepath", interactive=False)
                table = gr.Dataframe(headers=["Name", "Status", "Details"], label="Results",
                                     interactive=False, wrap=True)
                zip_file = gr.File(label="Download ZIP", interactive=False)

        look = [x_pct, y_pct, size, color, bold, font]
        screen = [template, participants, fmt, engine, prefill, fallback, test_mode, subject,
                  body, *look]
        outputs = [chat, session, preview, table, zip_file, fmt, engine, message]

        template.change(on_template_change, [template], [image_tools, placement], api_name=False)
        placement.select(on_click, [template, size, color, bold, font], [x_pct, y_pct, placement],
                         api_name=False)
        for control in look:
            control.change(on_placement_change, [template, *look], [placement], api_name=False)

        message.submit(respond, [message, chat, session, *screen], outputs, api_name="chat")
        for command, button in buttons.items():
            button.click(lambda *args, c=command: respond(c, *args), [chat, session, *screen],
                         outputs, api_name=command.replace(" ", "_"))
        demo.load(lambda: [{"role": "assistant", "content": HELLO}], outputs=[chat], api_name=False)
    return demo


def launch(port=7860, open_browser=True, jobs_dir="jobs"):
    allowed = [str(Path(jobs_dir).resolve())]
    build_app().launch(server_port=port, inbrowser=open_browser, allowed_paths=allowed)
