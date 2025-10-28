"""
Adagio Visitor IDs Updater

A Google Cloud Function that runs daily to update Firestore database
with user-visitor ID pairs retrieved from a query.

This function:
1. Executes a query to retrieve user-visitor ID pairs
2. Updates the 'adagio-teas-visitor-ids' Firestore database
3. Provides comprehensive logging for monitoring and debugging

Firestore Structure (Optimized for Lookup API):
- Database: 'adagio-teas-visitor-ids' (Firestore Native Mode)
- Collection: 'visitor-mappings'
- Document ID: user_id (for O(1) lookup performance)
- Document fields:
  - visitor_id: The visitor ID to return
  - last_updated: Timestamp for monitoring
  - source_updated_at: Data lineage timestamp

Lookup API Example:
GET /api/visitor-id/{user_id}
- Returns: {"visitor_id": "abc123"} or 404 if not found
"""

import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Any

from google.cloud import firestore
from google.cloud import bigquery
from google.cloud.exceptions import NotFound, GoogleCloudError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True
)
logger = logging.getLogger(__name__)


def get_user_visitor_pairs(lookback_days: int = 3) -> List[Dict[str, Any]]:
    """
    Retrieve user-visitor ID pairs from BigQuery.
    
    This function executes a query to get the latest user-visitor ID mappings.
    
    Args:
        lookback_days (int): Number of days to look back for data (default: 3)
    
    Returns:
        List[Dict[str, Any]]: List of dictionaries containing user_id and visitor_id pairs
        
    Raises:
        GoogleCloudError: If there's an error executing the BigQuery query
    """
    logger.info(f"Starting to retrieve user-visitor ID pairs from BigQuery (lookback: {lookback_days} days)")
    
    try:
        # Initialize BigQuery client
        client = bigquery.Client()
        
        # BigQuery query with configurable lookback period
        query = f"""
        SELECT
            user_id,
            visitor_id
        FROM (
            SELECT
                user_id,
                visitor_id,
                ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY event_timestamp DESC) AS rn
            FROM (
                SELECT 
                COALESCE(CAST(user_id AS INT64), (SELECT value.int_value FROM UNNEST(user_properties) WHERE KEY='user_id_crm')) AS user_id,
                user_pseudo_id AS visitor_id,
                event_timestamp
                FROM `retail-api-397423.analytics_293415264.events_*`
                WHERE _TABLE_SUFFIX >= FORMAT_DATE("%Y%m%d", DATE_SUB(CURRENT_DATE(), INTERVAL {lookback_days} DAY))
            )
            WHERE user_id IS NOT NULL
        )
        WHERE rn=1
        """
        
        logger.info(f"Executing BigQuery query: {query}")
        
        # Execute the query
        query_job = client.query(query)
        results = query_job.result()
        
        # Convert results to list of dictionaries
        user_visitor_pairs = []
        for row in results:
            user_visitor_pairs.append({
                'user_id': row.user_id,
                'visitor_id': row.visitor_id,
                'updated_at': datetime.utcnow().isoformat()  # Use current timestamp since query doesn't return updated_at
            })
        
        logger.info(f"Successfully retrieved {len(user_visitor_pairs)} user-visitor ID pairs")
        return user_visitor_pairs
        
    except GoogleCloudError as e:
        logger.error(f"BigQuery error occurred: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error retrieving user-visitor pairs: {str(e)}")
        raise


def update_firestore_database(user_visitor_pairs: List[Dict[str, Any]]) -> None:
    """
    Update the Firestore database with user-visitor ID pairs.
    
    Optimized for lookup API:
    - Document ID = user_id (for O(1) lookups)
    - Document contains visitor_id as primary field
    - Minimal data structure for fast API responses
    
    Args:
        user_visitor_pairs (List[Dict[str, Any]]): List of user-visitor ID pairs to update
        
    Raises:
        GoogleCloudError: If there's an error updating Firestore
    """
    logger.info(f"Starting Firestore update with {len(user_visitor_pairs)} records")
    
    try:
        # Initialize Firestore client with specific database ID
        db = firestore.Client(database='adagio-teas-visitor-ids')
        
        # Reference to the collection
        collection_ref = db.collection('visitor-mappings')
        
        # Batch update for efficiency (Firestore batch limit is 500 operations)
        batch_size = 500
        total_updated = 0
        
        for i in range(0, len(user_visitor_pairs), batch_size):
            batch = db.batch()
            batch_pairs = user_visitor_pairs[i:i + batch_size]
            
            for pair in batch_pairs:
                # Use user_id as document ID for O(1) lookup performance
                doc_ref = collection_ref.document(str(pair['user_id']))
                
                # Optimized document structure for lookup API
                # Minimal fields to reduce payload size and improve performance
                doc_data = {
                    'visitor_id': pair['visitor_id'],  # Primary field for API response
                    'last_updated': datetime.utcnow(),  # For monitoring/debugging
                    'source_updated_at': pair.get('updated_at')  # For data lineage
                }
                
                # Use merge=True to update existing documents or create new ones
                batch.set(doc_ref, doc_data, merge=True)
            
            # Commit this batch
            batch.commit()
            total_updated += len(batch_pairs)
            
            logger.info(f"Processed batch {i//batch_size + 1}: {len(batch_pairs)} records")
        
        logger.info(f"Successfully updated {total_updated} records in Firestore")
        
    except GoogleCloudError as e:
        logger.error(f"Firestore error occurred: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error updating Firestore: {str(e)}")
        raise


def adagio_visitor_ids_updater(request):
    """
    Main Cloud Function entry point.
    
    This function is triggered by Cloud Scheduler to run daily.
    It retrieves user-visitor ID pairs and updates the Firestore database.
    
    Args:
        request: The HTTP request object (can contain lookback_days parameter)
        
    Returns:
        dict: Response containing execution status and statistics
    """
    start_time = datetime.utcnow()
    logger.info("Starting Adagio Visitor IDs Updater function")
    
    try:
        # Get lookback_days from request body or environment variable
        lookback_days = 3  # Default value
        
        if request and hasattr(request, 'get_json'):
            try:
                request_data = request.get_json()
                if request_data and 'lookback_days' in request_data:
                    lookback_days = int(request_data['lookback_days'])
                    logger.info(f"Using lookback_days from request: {lookback_days}")
            except Exception as e:
                logger.warning(f"Could not parse request JSON: {e}")
        
        # Check environment variable as fallback
        env_lookback = os.environ.get('LOOKBACK_DAYS')
        if env_lookback:
            try:
                lookback_days = int(env_lookback)
                logger.info(f"Using lookback_days from environment: {lookback_days}")
            except ValueError:
                logger.warning(f"Invalid LOOKBACK_DAYS environment variable: {env_lookback}")
        
        # Step 1: Retrieve user-visitor ID pairs
        logger.info(f"Step 1: Retrieving user-visitor ID pairs from BigQuery (lookback: {lookback_days} days)")
        user_visitor_pairs = get_user_visitor_pairs(lookback_days)
        
        if not user_visitor_pairs:
            logger.warning("No user-visitor ID pairs found to update")
            return {
                'status': 'success',
                'message': 'No records to update',
                'records_processed': 0,
                'execution_time_seconds': (datetime.utcnow() - start_time).total_seconds()
            }
        
        # Step 2: Update Firestore database
        logger.info("Step 2: Updating Firestore database")
        update_firestore_database(user_visitor_pairs)
        
        # Calculate execution time
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info(f"Function completed successfully in {execution_time:.2f} seconds")
        
        return {
            'status': 'success',
            'message': f'Successfully updated {len(user_visitor_pairs)} records',
            'records_processed': len(user_visitor_pairs),
            'lookback_days': lookback_days,
            'execution_time_seconds': execution_time,
            'timestamp': start_time.isoformat()
        }
        
    except GoogleCloudError as e:
        error_msg = f"Google Cloud error: {str(e)}"
        logger.error(error_msg)
        return {
            'status': 'error',
            'message': error_msg,
            'execution_time_seconds': (datetime.utcnow() - start_time).total_seconds()
        }
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        logger.error(error_msg)
        return {
            'status': 'error',
            'message': error_msg,
            'execution_time_seconds': (datetime.utcnow() - start_time).total_seconds()
        }
