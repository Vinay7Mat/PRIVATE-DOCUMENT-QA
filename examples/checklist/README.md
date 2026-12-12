# Turn a notice into a checklist

Find multiple requests in a school circular or team update with local Qwen.
Each suggestion includes an action, owner, deadline, line number and source text.

## Run the school fair demo

Use Python 3.10+ and a running local Ollama server. From this directory run

    ollama pull qwen3.5:0.8b
    python checklist.py
    python checklist.py notice.txt --json

The first Python command uses a built-in notice. For the second, supply your own
UTF-8 file with one request per line, up to 60 lines and 4,000 characters.
Use --model to select another installed local model supporting structured output.
The script sends text to Ollama on 127.0.0.1. Run offline tests with

    python -m unittest discover

## Reading the results

In a demo run Maya had to submit the budget by Friday, Leo had to send the
invitations by June 5, and returning the keys had no named owner or deadline.
Missing details appear as ? in text and null in JSON. Dates stay as written.
The skipped count tracks invalid model suggestions.

The script checks phrases against one source line, restoring omitted articles
where possible. A matching phrase can still describe the wrong person, a fact
or a completed task. Review the source for errors and missed requests.
The script does not infer assignments across lines or create reminders.
