#!/usr/bin/env python3
"""
Unit tests for the CSV transformation script.
"""

import unittest
import json
import os
import tempfile
import csv
from transform_defect_csv import (
    remove_defect_id_from_tags,
    transform_event_data,
    process_row,
    transform_csv
)


class TestRemoveDefectIdFromTags(unittest.TestCase):
    """Test the remove_defect_id_from_tags function."""
    
    def test_remove_single_defect_id_at_end(self):
        """Test removing DEFECT_ID tag at the end."""
        result = remove_defect_id_from_tags("abc,efg,DEFECT_ID:1232323123")
        self.assertEqual(result, "abc,efg")
    
    def test_remove_defect_id_in_middle(self):
        """Test removing DEFECT_ID tag in the middle."""
        result = remove_defect_id_from_tags("abc,efg,DEFECT_ID:1232323123,xyz")
        self.assertEqual(result, "abc,efg,xyz")
    
    def test_no_defect_id(self):
        """Test with no DEFECT_ID tag present."""
        result = remove_defect_id_from_tags("abc,efg,xyz")
        self.assertEqual(result, "abc,efg,xyz")
    
    def test_empty_string(self):
        """Test with empty string."""
        result = remove_defect_id_from_tags("")
        self.assertEqual(result, "")
    
    def test_none_value(self):
        """Test with None value."""
        result = remove_defect_id_from_tags(None)
        self.assertEqual(result, "")
    
    def test_multiple_defect_ids(self):
        """Test removing multiple DEFECT_ID tags."""
        result = remove_defect_id_from_tags("abc,DEFECT_ID:111,efg,DEFECT_ID:222,xyz")
        self.assertEqual(result, "abc,efg,xyz")
    
    def test_only_defect_id(self):
        """Test with only DEFECT_ID tag."""
        result = remove_defect_id_from_tags("DEFECT_ID:1232323123")
        self.assertEqual(result, "")


class TestTransformEventData(unittest.TestCase):
    """Test the transform_event_data function."""
    
    def test_basic_transformation(self):
        """Test basic transformation with all fields."""
        event_data = {
            "defectId": "old-defect-123",
            "snsWatchers": ["watcher1", "watcher2"],
            "clientEventId": "old-client-id",
            "eventId": "evt-123",
            "alertingSystem": "system1",
            "applicationId": "app-456",
            "tags": "tag1,tag2,DEFECT_ID:12345,tag3",
            "InternalTestDefectIdentifier": "test-789"
        }
        
        result = transform_event_data(event_data, "12345")
        
        # Check fields are removed
        self.assertNotIn("defectId", result)
        self.assertNotIn("snsWatchers", result)
        
        # Check clientEventId is set correctly
        self.assertEqual(result["clientEventId"], "12345")
        
        # Check tags are transformed
        self.assertEqual(result["tags"], "tag1,tag2,tag3")
        
        # Check other fields are preserved
        self.assertEqual(result["eventId"], "evt-123")
        self.assertEqual(result["alertingSystem"], "system1")
        self.assertEqual(result["applicationId"], "app-456")
        self.assertEqual(result["InternalTestDefectIdentifier"], "test-789")
    
    def test_missing_optional_fields(self):
        """Test transformation when optional fields are missing."""
        event_data = {
            "eventId": "evt-123",
            "alertingSystem": "system1",
            "applicationId": "app-456"
        }
        
        result = transform_event_data(event_data, "12345")
        
        # Check clientEventId is set
        self.assertEqual(result["clientEventId"], "12345")
        
        # Check no errors for missing fields
        self.assertNotIn("defectId", result)
        self.assertNotIn("snsWatchers", result)
        self.assertNotIn("tags", result)


class TestProcessRow(unittest.TestCase):
    """Test the process_row function."""
    
    def test_valid_row(self):
        """Test processing a valid row."""
        nessie_request = {
            "defectId": "old-defect-123",
            "snsWatchers": ["watcher1"],
            "clientEventId": "old-client-id",
            "eventId": "evt-123",
            "alertingSystem": "system1",
            "applicationId": "app-456",
            "tags": "tag1,DEFECT_ID:12345,tag2",
            "InternalTestDefectIdentifier": "test-789"
        }
        
        execution_input = {
            "nessieRequest": json.dumps(nessie_request)
        }
        
        row = {
            "defectId": "12345",
            "executionArn": "arn:aws:states:example",
            "executionInput": json.dumps(execution_input)
        }
        
        result = process_row(row)
        
        self.assertIsNotNone(result)
        self.assertEqual(result["clientEventId"], "12345")
        self.assertEqual(result["eventId"], "evt-123")
        self.assertEqual(result["alertingSystem"], "system1")
        self.assertEqual(result["applicationId"], "app-456")
        self.assertEqual(result["InternalTestDefectIdentifier"], "test-789")
        
        # Parse eventData and verify transformations
        event_data = json.loads(result["eventData"])
        self.assertNotIn("defectId", event_data)
        self.assertNotIn("snsWatchers", event_data)
        self.assertEqual(event_data["tags"], "tag1,tag2")
    
    def test_invalid_json(self):
        """Test processing a row with invalid JSON."""
        row = {
            "defectId": "12345",
            "executionArn": "arn:aws:states:example",
            "executionInput": "not valid json"
        }
        
        result = process_row(row)
        self.assertIsNone(result)
    
    def test_missing_nessie_request(self):
        """Test processing a row without nessieRequest field."""
        execution_input = {
            "someOtherField": "value"
        }
        
        row = {
            "defectId": "12345",
            "executionArn": "arn:aws:states:example",
            "executionInput": json.dumps(execution_input)
        }
        
        result = process_row(row)
        self.assertIsNone(result)


class TestTransformCSV(unittest.TestCase):
    """Test the transform_csv function."""
    
    def test_full_transformation(self):
        """Test complete CSV transformation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            input_file = os.path.join(tmpdir, "input.csv")
            output_file = os.path.join(tmpdir, "output.csv")
            
            # Create input CSV
            nessie_request = {
                "defectId": "old-defect-123",
                "snsWatchers": ["watcher1"],
                "clientEventId": "old-client-id",
                "eventId": "evt-123",
                "alertingSystem": "system1",
                "applicationId": "app-456",
                "tags": "tag1,DEFECT_ID:12345,tag2",
                "InternalTestDefectIdentifier": "test-789"
            }
            
            execution_input = {
                "nessieRequest": json.dumps(nessie_request)
            }
            
            with open(input_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=["defectId", "executionArn", "executionInput"])
                writer.writeheader()
                writer.writerow({
                    "defectId": "12345",
                    "executionArn": "arn:aws:states:example",
                    "executionInput": json.dumps(execution_input)
                })
            
            # Transform
            successful, failed = transform_csv(input_file, output_file)
            
            # Verify
            self.assertEqual(successful, 1)
            self.assertEqual(failed, 0)
            
            # Check output
            with open(output_file, 'r') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                self.assertEqual(len(rows), 1)
                
                row = rows[0]
                self.assertEqual(row["clientEventId"], "12345")
                self.assertEqual(row["eventId"], "evt-123")
                self.assertEqual(row["alertingSystem"], "system1")
                self.assertEqual(row["applicationId"], "app-456")
                self.assertEqual(row["InternalTestDefectIdentifier"], "test-789")
                
                event_data = json.loads(row["eventData"])
                self.assertEqual(event_data["tags"], "tag1,tag2")


if __name__ == "__main__":
    unittest.main()
