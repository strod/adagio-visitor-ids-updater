#!/usr/bin/env python3
"""
Example Lookup API for Adagio Visitor IDs

This is an example of how your lookup API would work with the optimized
Firestore structure created by the adagio-visitor-ids-updater function.

Usage:
    GET /api/visitor-id/{user_id}
    Returns: {"visitor_id": "abc123"} or 404 if not found
"""

from flask import Flask, jsonify, request
from google.cloud import firestore
from google.cloud.exceptions import NotFound
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Initialize Firestore client
db = firestore.Client()


@app.route('/api/visitor-id/<user_id>', methods=['GET'])
def get_visitor_id(user_id):
    """
    Lookup visitor ID for a given user ID.
    
    Args:
        user_id (str): The user ID to lookup
        
    Returns:
        JSON response with visitor_id or 404 if not found
    """
    try:
        logger.info(f"Looking up visitor ID for user_id: {user_id}")
        
        # Direct document lookup using user_id as document ID
        # This is O(1) performance - very fast!
        doc_ref = db.collection('adagio-teas-visitor-ids').document(str(user_id))
        doc = doc_ref.get()
        
        if doc.exists:
            data = doc.to_dict()
            visitor_id = data.get('visitor_id')
            
            if visitor_id:
                logger.info(f"Found visitor_id: {visitor_id} for user_id: {user_id}")
                return jsonify({
                    'visitor_id': visitor_id,
                    'user_id': user_id,
                    'last_updated': data.get('last_updated').isoformat() if data.get('last_updated') else None
                }), 200
            else:
                logger.warning(f"Document exists but visitor_id is missing for user_id: {user_id}")
                return jsonify({'error': 'Visitor ID not found'}), 404
        else:
            logger.info(f"No document found for user_id: {user_id}")
            return jsonify({'error': 'User ID not found'}), 404
            
    except Exception as e:
        logger.error(f"Error looking up visitor ID for user_id {user_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'adagio-visitor-lookup-api'}), 200


@app.route('/stats', methods=['GET'])
def get_stats():
    """
    Get collection statistics for monitoring.
    Note: This is expensive for large collections, use sparingly.
    """
    try:
        collection_ref = db.collection('adagio-teas-visitor-ids')
        docs = collection_ref.limit(1).stream()
        
        # Count documents (this is expensive for large collections)
        count = 0
        for doc in collection_ref.stream():
            count += 1
            if count >= 1000:  # Limit to prevent timeout
                break
        
        return jsonify({
            'total_documents': count,
            'collection': 'adagio-teas-visitor-ids',
            'note': 'Count limited to 1000 for performance'
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({'error': 'Failed to get stats'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
