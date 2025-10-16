# Defect CSV Transformation Tool

This repository now includes a Python script for transforming CSV data containing defect execution information.

## Location

The transformation script is located at: `scripts/transform_defect_csv.py`

## Overview

The script processes CSV files containing defect execution data, extracting and transforming nested JSON structures according to specific business rules.

## Quick Start

```bash
# Basic usage
python3 scripts/transform_defect_csv.py input.csv output.csv

# Strict mode (stop on first error)
python3 scripts/transform_defect_csv.py input.csv output.csv --strict

# View help
python3 scripts/transform_defect_csv.py --help
```

## Features

- ✅ Parses nested JSON structures from CSV columns
- ✅ Transforms data according to business rules
- ✅ Removes sensitive fields (defectId, snsWatchers)
- ✅ Filters tags to remove DEFECT_ID entries
- ✅ Comprehensive error handling
- ✅ Skip malformed rows or fail-fast mode
- ✅ Detailed logging of processing results

## Input/Output Format

### Input CSV Columns
- `defectId` - Unique identifier for the defect
- `executionArn` - ARN of the execution (not used in transformation)
- `executionInput` - JSON string containing execution data with nested `nessieRequest`

### Output CSV Columns
- `clientEventId` - Set to the defectId from input
- `eventId` - Event identifier
- `alertingSystem` - Alerting system name
- `applicationId` - Application identifier
- `eventData` - Full transformed event data as JSON string
- `InternalTestDefectIdentifier` - Test identifier (if present)

## Transformation Rules

1. Parse `executionInput` as JSON
2. Extract and parse `nessieRequest` field (stringified JSON)
3. Transform the resulting object:
   - Remove `defectId` field
   - Remove `snsWatchers` field
   - Set `clientEventId` to input CSV's `defectId`
   - Clean `tags` field by removing items starting with `DEFECT_ID:`

## Examples

See `scripts/README.md` for detailed examples and usage instructions.

## Testing

Run the included test suite:

```bash
python3 scripts/test_transform.py -v
```

## Requirements

- Python 3.x (uses standard library only)
- No external dependencies required

## Support

For issues or questions about this tool, please refer to the documentation in `scripts/README.md`.
