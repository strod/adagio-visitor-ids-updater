#!/usr/bin/env python3
"""
Test script for the Adagio Visitor IDs Updater function.
This script helps test the function locally before deployment.
"""

import json
import sys
from datetime import datetime
from main import adagio_visitor_ids_updater


def test_function():
    """Test the Cloud Function locally."""
    print("🧪 Testing Adagio Visitor IDs Updater function...")
    print("=" * 50)
    
    # Create a mock request object
    class MockRequest:
        def __init__(self):
            self.method = 'POST'
            self.headers = {'Content-Type': 'application/json'}
            self.data = json.dumps({})
    
    mock_request = MockRequest()
    
    try:
        # Call the function
        result = adagio_visitor_ids_updater(mock_request)
        
        # Display results
        print("✅ Function executed successfully!")
        print(f"📊 Result: {json.dumps(result, indent=2)}")
        
        if result.get('status') == 'success':
            print(f"🎉 Processed {result.get('records_processed', 0)} records")
            print(f"⏱️ Execution time: {result.get('execution_time_seconds', 0):.2f} seconds")
        else:
            print(f"❌ Error: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        sys.exit(1)
    
    print("=" * 50)
    print("✅ Test completed!")


if __name__ == "__main__":
    test_function()
