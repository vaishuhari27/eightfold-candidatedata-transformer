# Multi-Source Candidate Data Transformer

## Requirements

- Python 3.10 or above
- tabulate

Install the required dependency:

```bash
pip install tabulate
```

or

```bash
py -m pip install tabulate
```

---

## Project Files

```
candidate-transformer/

├── transformer.py
├── parser.py
├── canonical.py
├── projection.py
├── utils.py

├── config.json

├── recruiter_edge_cases.csv
├── recruiter_notes_edge_cases.txt

└── output/
```

---

## Running the Project

Run the transformer using:

```bash
py transformer.py --csv recruiter_edge_cases.csv --notes recruiter_notes_edge_cases.txt --config config.json
```

or

```bash
python transformer.py --csv recruiter_edge_cases.csv --notes recruiter_notes_edge_cases.txt --config config.json
```

---

## Output

The program will:

- Display a summary table of the canonical candidate profiles in the terminal.
- Generate the final projected JSON file at:

```
output/output.json
```

---

## Using a Different Configuration

To generate a different output schema, provide another configuration file:

```bash
py transformer.py --csv recruiter_edge_cases.csv --notes recruiter_notes_edge_cases.txt --config <your_config_file>.json
```

The transformer will apply the new configuration without requiring any code changes.