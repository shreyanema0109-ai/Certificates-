import tkinter as tk
from tkinter import filedialog, messagebox
from google import genai
from pypdf import PdfReader
import os
import threading

# GEMINI API CONFIGURATION

API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.8-flash"

client = None

if API_KEY:
    client = genai.Client(api_key=API_KEY)

# PDF VARIABLES

pdf_text = ""
pdf_name = ""

# SELECT PDF

def select_pdf():

    global pdf_text, pdf_name

    file_path = filedialog.askopenfilename(
        title="Select a PDF file",
        filetypes=[("PDF files", "*.pdf")]
    )

    if not file_path:
        return

    try:
        reader = PdfReader(file_path)

        extracted_text = ""

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                extracted_text += page_text + "\n"

        if not extracted_text.strip():
            messagebox.showwarning(
                "No text found",
                "This PDF may contain scanned images instead of selectable text."
            )
            return

        pdf_text = extracted_text
        pdf_name = os.path.basename(file_path)

        pdf_label.config(
            text="Selected PDF: " + pdf_name
        )

        output_box.delete("1.0", tk.END)
        output_box.insert(
            tk.END,
            "PDF loaded successfully!\n"
            "You can now enter your question."
        )

    except Exception as error:
        messagebox.showerror(
            "PDF Error",
            str(error)
        )

# ASK GEMINI

def get_answer(question):

    # Limit the text sent to Gemini
    document_text = pdf_text[:25000]

    prompt = f"""
You are a helpful question-answering assistant.

Answer the user's question using the information
provided in the PDF below.

If the answer is not present in the PDF,
clearly say that the information was not found
in the selected PDF.

PDF CONTENT:
{document_text}

QUESTION:
{question}

ANSWER:
"""
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text

# RUN BUTTON FUNCTION

def solve_question():

    if not API_KEY or client is None:
        messagebox.showerror(
            "API Key Missing",
            "Please set your GEMINI_API_KEY in the terminal."
        )
        return

    if not pdf_text:
        messagebox.showwarning(
            "PDF Not Selected",
            "Please select a PDF first."
        )
        return

    question = question_box.get("1.0", tk.END).strip()

    if not question:
        messagebox.showwarning(
            "Question Missing",
            "Please enter a question."
        )
        return

    run_button.config(state=tk.DISABLED)
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "Reading PDF and generating answer...")

    # Run API request in background so the window stays responsive
    threading.Thread(
        target=process_question,
        args=(question,),
        daemon=True
    ).start()

def process_question(question):

    try:
        answer = get_answer(question)

        root.after(
            0,
            show_answer,
            answer
        )

    except Exception as error:

        root.after(
            0,
            show_error,
            str(error)
        )

def show_answer(answer):

    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, answer)

    run_button.config(state=tk.NORMAL)

def show_error(error):

    output_box.delete("1.0", tk.END)

    if "429" in error or "RESOURCE_EXHAUSTED" in error:
        output_box.insert(
            tk.END,
            "Gemini API quota or rate limit reached.\n"
            "Please check your Google AI Studio usage."
        )
    else:
        output_box.insert(
            tk.END,
            "An error occurred:\n" + error
        )

    run_button.config(state=tk.NORMAL)

# CLEAR BUTTON

def clear_all():

    question_box.delete("1.0", tk.END)
    output_box.delete("1.0", tk.END)

# GUI WINDOW

root = tk.Tk()

root.title("PDF Question Solver")
root.geometry("750x650")

title_label = tk.Label(
    root,
    text="PDF QUESTION SOLVER",
    font=("Arial", 20, "bold")
)

title_label.pack(pady=15)

select_button = tk.Button(
    root,
    text="SELECT PDF",
    command=select_pdf,
    font=("Arial", 12)
)

select_button.pack(pady=10)

pdf_label = tk.Label(
    root,
    text="No PDF selected",
    font=("Arial", 10)
)

pdf_label.pack(pady=5)

question_label = tk.Label(
    root,
    text="Enter your question:",
    font=("Arial", 12, "bold")
)

question_label.pack(pady=5)

question_box = tk.Text(
    root,
    height=5,
    width=75,
    font=("Arial", 11)
)

question_box.pack(pady=5)

run_button = tk.Button(
    root,
    text="RUN",
    command=solve_question,
    font=("Arial", 12, "bold")
)

run_button.pack(pady=10)

clear_button = tk.Button(
    root,
    text="CLEAR",
    command=clear_all,
    font=("Arial", 10)
)

clear_button.pack(pady=5)


answer_label = tk.Label(
    root,
    text="Answer:",
    font=("Arial", 12, "bold")
)

answer_label.pack(pady=5)

output_box = tk.Text(
    root,
    height=15,
    width=75,
    font=("Arial", 11),
    wrap=tk.WORD
)

output_box.pack(pady=5)

root.mainloop()
