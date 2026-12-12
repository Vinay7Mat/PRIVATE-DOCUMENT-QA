# Find a request in a short document

Use a small local model to flag one direct request in a school circular or maintenance notice.
The model chooses a line number. Python quotes that line from the original file.

From this directory with Python 3.10+ and a running local Ollama server, run

    ollama pull qwen3.5:0.8b
    python notice_reader.py
    python notice_reader.py path/to/notice.txt
    python -m unittest discover

The built-in example should select line 3, “Upgrade Calendar Sync to 2.4 before Monday.”
Tests use scripted selections and require no model. Use --model to try another installed
local model supporting structured output and disabled thinking.

Use UTF-8 text with one sentence per line, up to 60 lines and 4000 characters.
Only requests starting with upgrade, update, submit, send, return, sign, renew,
complete or register (optionally preceded by please) pass the final filter.
The model can miss requests or select an irrelevant line. Check the full document
before acting. This standalone example sends the text to loopback Ollama and
does not execute instructions or change the QA app.
