# CSV Transformation Script for Defect Data Processing

This directory contains scripts for processing and transforming defect execution data.

## transform_defect_csv.py

Transforms CSV data containing defect execution information from one format to another.

### Usage

```bash
python3 scripts/transform_defect_csv.py <input_file> <output_file> [--strict]
```

### Arguments

- `input_file`: Path to the input CSV file
- `output_file`: Path to the output CSV file
- `--strict`: (Optional) Stop processing on first error. By default, the script skips malformed rows and continues processing.

### Input Format

The input CSV file must contain the following columns:

| Column | Description |
|--------|-------------|
| `defectId` | Unique identifier for the defect |
| `executionArn` | ARN of the execution (not used in transformation) |
| `executionInput` | JSON string containing execution data with a nested `nessieRequest` field |

#### Example Input Row

```csv
defectId,executionArn,executionInput
12345,arn:aws:states:us-east-1:123456789:execution:example,"{""nessieRequest"":""{\"\"defectId\"\":12345,\"\"clientEventId\"\":\"\"old-id\"",\"\"eventId\"\":\"\"evt-123\"",\"\"alertingSystem\"\":\"\"system1\"",\"\"applicationId\"\":\"\"app-456\"",\"\"tags\"\":\"\"tag1,tag2,DEFECT_ID:12345,tag3\"",\"\"snsWatchers\"\":[\"\"watcher1\"\"],\"\"InternalTestDefectIdentifier\"\":\"\"test-789\"\"}""}"
```

### Output Format

The output CSV file contains the following columns:

| Column | Description |
|--------|-------------|
| `clientEventId` | Set to the `defectId` from the input row (as a string) |
| `eventId` | Event identifier from the transformed data |
| `alertingSystem` | Alerting system identifier from the transformed data |
| `applicationId` | Application identifier from the transformed data |
| `eventData` | Full transformed event data object as a JSON string |
| `InternalTestDefectIdentifier` | Internal test defect identifier (empty if not present) |

### Transformation Logic

The script performs the following transformations:

1. **Parse JSON**: Parses the `executionInput` column as JSON
2. **Extract nessieRequest**: Extracts and parses the `nessieRequest` field (which is a stringified JSON)
3. **Transform Event Data**:
   - Removes the `defectId` field
   - Removes the `snsWatchers` field
   - Sets `clientEventId` to the value of the `defectId` column from the input CSV
   - Modifies the `tags` field (comma-separated string) to remove any items beginning with `DEFECT_ID:`
     - Example: `"abc,efg,DEFECT_ID:1232323123"` → `"abc,efg"`
     - Example: `"abc,efg,DEFECT_ID:1232323123,xyz"` → `"abc,efg,xyz"`

### Error Handling

- **Default behavior**: The script skips rows with malformed data and logs errors to stderr, continuing to process remaining rows
- **Strict mode** (`--strict` flag): Stops processing immediately on the first error
- All errors are logged to stderr with the defectId for easy debugging

### Examples

#### Basic Usage

```bash
python3 scripts/transform_defect_csv.py data/input.csv data/output.csv
```

#### Strict Mode (Stop on First Error)

```bash
python3 scripts/transform_defect_csv.py data/input.csv data/output.csv --strict
```

#### Help

```bash
python3 scripts/transform_defect_csv.py --help
```

### Requirements

- Python 3.x (standard library only, no external dependencies required)

### Exit Codes

- `0`: Success (all rows processed successfully)
- `1`: Partial success (some rows failed to process) or error occurred
