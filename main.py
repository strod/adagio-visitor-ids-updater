"""
Adagio Visitor IDs Updater

A Google Cloud Function that runs daily to update Firestore database
with user-visitor ID pairs retrieved from a query.

This function:
1. Executes a query to retrieve user-visitor ID pairs
2. Updates the 'adagio-teas-visitor-ids' Firestore database
3. Provides comprehensive logging for monitoring and debugging
"""

import json
import logging
from datetime import datetime
from typing import List, Dict, Any

from google.cloud import firestore
from google.cloud import bigquery
from google.cloud.exceptions import NotFound, GoogleCloudError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_user_visitor_pairs() -> List[Dict[str, Any]]:
    """
    Retrieve user-visitor ID pairs from BigQuery.
    
    This function executes a query to get the latest user-visitor ID mappings.
    You should replace the query with your actual BigQuery query.
    
    Returns:
        List[Dict[str, Any]]: List of dictionaries containing user_id and visitor_id pairs
        
    Raises:
        GoogleCloudError: If there's an error executing the BigQuery query
    """
    logger.info("Starting to retrieve user-visitor ID pairs from BigQuery")
    
    try:
        # Initialize BigQuery client
        client = bigquery.Client()
        
        # TODO: Replace this query with your actual BigQuery query
        # This is a placeholder query - you should modify it based on your data source
        query = """
        SELECT 
            user_id,
            visitor_id,
            updated_at
        FROM `your-project.your_dataset.your_table`
        WHERE updated_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 DAY)
        ORDER BY updated_at DESC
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
                'updated_at': row.updated_at.isoformat() if row.updated_at else None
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
    
    Args:
        user_visitor_pairs (List[Dict[str, Any]]): List of user-visitor ID pairs to update
        
    Raises:
        GoogleCloudError: If there's an error updating Firestore
    """
    logger.info(f"Starting Firestore update with {len(user_visitor_pairs)} records")
    
    try:
        # Initialize Firestore client
        db = firestore.Client()
        
        # Reference to the collection
        collection_ref = db.collection('adagio-teas-visitor-ids')
        
        # Batch update for efficiency
        batch = db.batch()
        updated_count = 0
        
        for pair in user_visitor_pairs:
            # Use user_id as document ID for easy lookup
            doc_ref = collection_ref.document(str(pair['user_id']))
            
            # Prepare document data
            doc_data = {
                'user_id': pair['user_id'],
                'visitor_id': pair['visitor_id'],
                'last_updated': datetime.utcnow(),
                'source_updated_at': pair.get('updated_at')
            }
            
            # Add to batch
            batch.set(doc_ref, doc_data, merge=True)
            updated_count += 1
        
        # Commit the batch
        batch.commit()
        
        logger.info(f"Successfully updated {updated_count} records in Firestore")
        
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
        request: The HTTP request object (unused for scheduled functions)
        
    Returns:
        dict: Response containing execution status and statistics
    """
    start_time = datetime.utcnow()
    logger.info("Starting Adagio Visitor IDs Updater function")
    
    try:
        # Step 1: Retrieve user-visitor ID pairs
        logger.info("Step 1: Retrieving user-visitor ID pairs from BigQuery")
        user_visitor_pairs = get_user_visitor_pairs()
        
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
