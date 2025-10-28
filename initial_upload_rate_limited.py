#!/usr/bin/env python3
"""
Initial Data Upload Script for Adagio Visitor IDs - Rate Limited

This script processes the data with delays between chunks to respect rate limits.
"""

import json
import os
import time
from main import get_user_visitor_pairs, update_firestore_database

def process_with_rate_limiting(user_visitor_pairs, chunk_size=5000, delay_seconds=2):
    """Process the data with rate limiting."""
    total_processed = 0
    total_chunks = (len(user_visitor_pairs) + chunk_size - 1) // chunk_size
    
    print(f"📦 Processing {len(user_visitor_pairs)} records in {total_chunks} chunks of {chunk_size}")
    print(f"⏱️  Delay between chunks: {delay_seconds} seconds")
    
    for i in range(0, len(user_visitor_pairs), chunk_size):
        chunk = user_visitor_pairs[i:i + chunk_size]
        chunk_num = i // chunk_size + 1
        
        print(f"⏳ Processing chunk {chunk_num}/{total_chunks} ({len(chunk)} records)...")
        
        try:
            update_firestore_database(chunk)
            total_processed += len(chunk)
            print(f"✅ Chunk {chunk_num} completed successfully ({total_processed:,} total)")
            
            # Add delay between chunks (except for the last one)
            if chunk_num < total_chunks:
                print(f"⏸️  Waiting {delay_seconds} seconds before next chunk...")
                time.sleep(delay_seconds)
                
        except Exception as e:
            print(f"❌ Chunk {chunk_num} failed: {str(e)}")
            print(f"🔄 Retrying chunk {chunk_num} after longer delay...")
            time.sleep(10)  # Longer delay on error
            
            try:
                update_firestore_database(chunk)
                total_processed += len(chunk)
                print(f"✅ Chunk {chunk_num} retry successful ({total_processed:,} total)")
            except Exception as retry_error:
                print(f"❌ Chunk {chunk_num} retry failed: {str(retry_error)}")
                raise
    
    return total_processed

def main():
    print("🚀 Starting Initial Data Upload for Adagio Visitor IDs (Rate Limited)")
    print("=" * 70)
    
    # Set lookback to 2 years (730 days)
    lookback_days = 730
    print(f"📅 Lookback period: {lookback_days} days (2 years)")
    print(f"📊 This will process data from the last 2 years")
    print()
    
    try:
        # Step 1: Retrieve user-visitor ID pairs
        print("📊 Step 1: Retrieving user-visitor ID pairs from BigQuery...")
        user_visitor_pairs = get_user_visitor_pairs(lookback_days)
        
        if not user_visitor_pairs:
            print("❌ No user-visitor ID pairs found to update")
            return 1
        
        print(f"✅ Retrieved {len(user_visitor_pairs):,} user-visitor ID pairs")
        
        # Step 2: Process with rate limiting
        print("📦 Step 2: Processing data with rate limiting...")
        total_processed = process_with_rate_limiting(user_visitor_pairs, chunk_size=5000, delay_seconds=3)
        
        print("=" * 70)
        print(f"🎉 SUCCESS!")
        print(f"📊 Total records processed: {total_processed:,}")
        print(f"📅 Lookback period: {lookback_days} days")
        print("=" * 70)
        print("🏁 Initial upload completed successfully!")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error during upload: {str(e)}")
        return 1

if __name__ == "__main__":
    exit(main())
