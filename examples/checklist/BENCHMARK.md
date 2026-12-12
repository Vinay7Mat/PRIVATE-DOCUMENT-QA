# Local checklist benchmark

From examples/checklist with Ollama running and both models installed, run

    python benchmark.py --repeats 3 > results.json

Use --models followed by one or more installed tags to change the comparison.
Each model gets one unmeasured warm-up. Timed calls include local generation
and checklist validation. JSON includes all accepted tasks and per-case counts.

## One local run

Four synthetic English notices, five expected tasks, one pass per model.
The accompanying qwen3.5.json and gemma4.json contain the individual results.

| Model | Exact matches | Extra | Missed | Micro F1 | Median per notice |
| --- | ---: | ---: | ---: | ---: | ---: |
| qwen3.5:0.8b | 3 | 2 | 2 | 0.600 | 1.21 s |
| gemma4:e4b | 4 | 0 | 1 | 0.889 | 4.99 s |

A match requires identical line, action phrase, owner and deadline. A different
phrase counts as both an extra and a miss. Qwen included Priya's name and
"must" in the action phrase and treated Alex's completed work as pending.
Gemma missed the request to return the keys. Both returned no accepted tasks
for the informational notice.

This is a small pipeline check. Machine load, prompt wording and model versions
can change the results. It does not measure general model quality or memory.
CI runs the offline tests only. To reproduce them in a fresh Python 3.11 environment run

    python -m pip install -r requirements.txt -r requirements-media.txt reportlab
    python -m unittest discover -v
