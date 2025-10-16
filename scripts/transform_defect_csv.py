#!/usr/bin/env python3
"""
CSV Transformation Script for Defect Data Processing

This script transforms CSV data containing defect execution information.
It parses JSON data from input columns, applies transformations, and outputs
a new CSV with the processed data.
"""

import csv
import json
import argparse
import sys
from typing import Dict, Any, Optional


def remove_defect_id_from_tags(tags: Optional[str]) -> str:
    """
    Remove any tag items beginning with 'DEFECT_ID:' from a comma-separated string.
    
    Args:
        tags: Comma-separated string of tags
        
    Returns:
        Comma-separated string with DEFECT_ID tags removed
        
    Examples:
        >>> remove_defect_id_from_tags("abc,efg,DEFECT_ID:1232323123")
        "abc,efg"
        >>> remove_defect_id_from_tags("abc,efg,DEFECT_ID:1232323123,xyz")
        "abc,efg,xyz"
    """
    if not tags:
        return ""
    
    tag_list = [tag.strip() for tag in tags.split(",")]
    filtered_tags = [tag for tag in tag_list if not tag.startswith("DEFECT_ID:")]
    return ",".join(filtered_tags)


def transform_event_data(event_data: Dict[str, Any], defect_id: str) -> Dict[str, Any]:
    """
    Transform the event data according to business rules.
    
    Args:
        event_data: The deserialized nessieRequest object
        defect_id: The defect ID from the CSV row
        
    Returns:
        Transformed event data dictionary
    """
    transformed = event_data.copy()
    
    # Remove fields
    transformed.pop("defectId", None)
    transformed.pop("snsWatchers", None)
    
    # Set clientEventId to defectId from CSV
    transformed["clientEventId"] = str(defect_id)
    
    # Transform tags field
    if "tags" in transformed:
        transformed["tags"] = remove_defect_id_from_tags(transformed["tags"])
    
    return transformed


def process_row(row: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """
    Process a single CSV row and extract/transform data.
    
    Args:
        row: Dictionary representing a CSV row
        
    Returns:
        Dictionary with output columns, or None if processing fails
    """
    try:
        defect_id = row.get("defectId", "").strip()
        execution_input = row.get("executionInput", "").strip()
        
        if not execution_input:
            raise ValueError("executionInput is empty")
        
        # Parse executionInput as JSON
        execution_data = json.loads(execution_input)
        
        # Extract nessieRequest (which is a stringified JSON)
        nessie_request_str = execution_data.get("nessieRequest")
        if not nessie_request_str:
            raise ValueError("nessieRequest field not found in executionInput")
        
        # Deserialize nessieRequest string into eventData object
        event_data = json.loads(nessie_request_str)
        
        # Transform the event data
        transformed_event_data = transform_event_data(event_data, defect_id)
        
        # Extract output fields
        output = {
            "clientEventId": transformed_event_data.get("clientEventId", ""),
            "eventId": transformed_event_data.get("eventId", ""),
            "alertingSystem": transformed_event_data.get("alertingSystem", ""),
            "applicationId": transformed_event_data.get("applicationId", ""),
            "eventData": json.dumps(transformed_event_data),
            "InternalTestDefectIdentifier": transformed_event_data.get("InternalTestDefectIdentifier", "")
        }
        
        return output
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error for defectId {row.get('defectId', 'unknown')}: {e}", 
              file=sys.stderr)
        return None
    except Exception as e:
        print(f"Error processing defectId {row.get('defectId', 'unknown')}: {e}", 
              file=sys.stderr)
        return None


def transform_csv(input_file: str, output_file: str, skip_errors: bool = True) -> tuple[int, int]:
    """
    Transform the input CSV file and write results to output CSV file.
    
    Args:
        input_file: Path to input CSV file
        output_file: Path to output CSV file
        skip_errors: If True, skip rows with errors; if False, stop on first error
        
    Returns:
        Tuple of (successful_rows, failed_rows)
    """
    output_columns = [
        "clientEventId",
        "eventId", 
        "alertingSystem",
        "applicationId",
        "eventData",
        "InternalTestDefectIdentifier"
    ]
    
    successful_rows = 0
    failed_rows = 0
    
    try:
        with open(input_file, 'r', encoding='utf-8') as infile, \
             open(output_file, 'w', encoding='utf-8', newline='') as outfile:
            
            reader = csv.DictReader(infile)
            writer = csv.DictWriter(outfile, fieldnames=output_columns)
            writer.writeheader()
            
            for row_num, row in enumerate(reader, start=2):  # Start at 2 to account for header
                result = process_row(row)
                
                if result is not None:
                    writer.writerow(result)
                    successful_rows += 1
                else:
                    failed_rows += 1
                    if not skip_errors:
                        raise RuntimeError(f"Error processing row {row_num}, stopping due to skip_errors=False")
                        
    except FileNotFoundError as e:
        print(f"File not found: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
    
    return successful_rows, failed_rows


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Transform CSV data containing defect execution information",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s input.csv output.csv
  %(prog)s input.csv output.csv --strict
        """
    )
    
    parser.add_argument(
        "input_file",
        help="Path to input CSV file"
    )
    
    parser.add_argument(
        "output_file",
        help="Path to output CSV file"
    )
    
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Stop processing on first error (default: skip errors and continue)"
    )
    
    args = parser.parse_args()
    
    print(f"Processing {args.input_file}...")
    successful, failed = transform_csv(
        args.input_file, 
        args.output_file, 
        skip_errors=not args.strict
    )
    
    print(f"\nTransformation complete!")
    print(f"  Successfully processed: {successful} rows")
    print(f"  Failed to process: {failed} rows")
    print(f"  Output written to: {args.output_file}")
    
    if failed > 0:
        print(f"\nWarning: {failed} rows failed to process. Check stderr for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()
