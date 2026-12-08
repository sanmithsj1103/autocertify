from pathlib import Path

import gradio as gr


def describe_file(path):
    if path is None:
        return "No file uploaded yet."
    p = Path(path)
    return f"Received '{p.name}' ({p.stat().st_size} bytes)"


with gr.Blocks(title="AutoCertify: hello") as demo:
    gr.Markdown("# Hello, AutoCertify")
    upload = gr.File(label="Upload any file", type="filepath")
    button = gr.Button("Check file")
    result = gr.Textbox(label="Result")
    button.click(describe_file, inputs=upload, outputs=result)

if __name__ == "__main__":
    demo.launch()


