# DocOS - AI-Native PDF Editor

DocOS is a "magic layers" style document editor that treats every PDF page as a visual scene. Instead of flattening PDFs into plain text, it decomposes them into structured, editable layers using AI vision models.

This is a prototype MVP designed specifically to run in **Google Colab** and use **Google Drive** for persistence.

## Features
- **PDF Ingestion & Rasterization:** Converts PDFs into high-quality images.
- **AI Vision Understanding:** Uses Gemini VLM to extract text, tables, formulas, and diagrams as editable bounding boxes.
- **Magic Layers UI:** Edit document elements natively in the browser just like a design tool.
- **Natural Language Editing:** Select a text block and say "Translate to Spanish" or "Make this simpler".
- **OCR Correction Logging:** Manual corrections are saved as JSONL datasets for future model fine-tuning.
- **High-Fidelity Export:** Export the reconstructed document to DOCX, HTML, or PDF preserving layout.

## How to Run in Google Colab

1. **Upload Code to GitHub:** Push this entire repository to a GitHub repo (public or private).
2. **Open Colab:** Go to [Google Colab](https://colab.research.google.com/) and upload `colab_notebook.ipynb`.
3. **Execute:** Run the cells in the notebook top-to-bottom.
   - It will mount your Google Drive.
   - It will ask for the GitHub repo URL.
   - It will ask for a **Gemini API Key** (required for AI capabilities).
   - It will ask for an **ngrok Auth Token** (required to access the Next.js UI from Colab).
4. **Access the App:** The final cell will print a URL. Click it to open the DocOS interface in your browser.

## Tech Stack
- **Frontend:** Next.js 14, TypeScript, Tailwind CSS, Zustand, React-Konva.
- **Backend:** Python 3.10+, FastAPI, PyMuPDF.
- **AI Models:** Google Gemini 2.0 Flash (via `google-generativeai`).
- **Storage:** Google Drive (Mounted local filesystem).
- **Export:** `python-docx`, `reportlab`.

## Project Structure
- `/app/backend`: FastAPI server handling PDF processing, AI routing, and exports.
- `/app/frontend`: Next.js application providing the visual editor interface.
- `/colab_notebook.ipynb`: The primary entry point for execution.

## Limitations & Future Work
- This is a Colab-first prototype. It does not have authentication or multi-user support (by design).
- If Gemini API keys are not provided, it falls back to a limited PyMuPDF local extraction mode.
- Local open-source VLMs (like Florence-2) are stubbed out for future integration.
