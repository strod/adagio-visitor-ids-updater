# Adagio Visitor IDs Updater

A Google Cloud Function that runs daily to update Firestore database with user-visitor ID pairs retrieved from BigQuery.

## Overview

This project contains a Google Cloud Function that:
- Runs daily via Cloud Scheduler
- Executes a BigQuery query to retrieve user-visitor ID pairs
- Updates the `adagio-teas-visitor-ids` Firestore database
- Provides comprehensive logging for monitoring and debugging

## Project Structure

```
adagio-visitor-ids-updater/
├── main.py                 # Main Cloud Function code
├── requirements.txt        # Python dependencies
├── .gcloudignore          # Files to ignore during deployment
├── cloudbuild.yaml        # Cloud Build configuration
├── scheduler.yaml         # Cloud Scheduler configuration
└── README.md              # This file
```

## Setup Instructions

### Prerequisites

1. Google Cloud Project with the following APIs enabled:
   - Cloud Functions API
   - Cloud Scheduler API
   - BigQuery API
   - Firestore API
   - Cloud Build API

2. Service account with the following roles:
   - Cloud Functions Developer
   - Cloud Scheduler Admin
   - BigQuery Data Viewer
   - Cloud Datastore User

### Configuration

1. **Configure Lookback Period**: Set how many days to look back for data:
   - **Environment Variable**: `LOOKBACK_DAYS=3` (default: 3 days)
   - **Request Parameter**: `{"lookback_days": 7}` in HTTP request body
   - **Deployment**: Update `deploy.sh` or `cloudbuild.yaml`

2. **Configure Firestore Collection**: The function updates the `adagio-teas-visitor-ids` collection. Ensure this collection exists in your Firestore database.

3. **BigQuery Query**: The query automatically uses the configured lookback period:
   ```sql
   WHERE _TABLE_SUFFIX >= FORMAT_DATE("%Y%m%d", DATE_SUB(CURRENT_DATE(), INTERVAL {lookback_days} DAY))
   ```

### Deployment

1. **Deploy the Cloud Function**:
   ```bash
   gcloud functions deploy adagio-visitor-ids-updater \
     --runtime python39 \
     --trigger-http \
     --entry-point adagio_visitor_ids_updater \
     --source . \
     --memory 256MB \
     --timeout 540s
   ```

2. **Set up Cloud Scheduler**:
   ```bash
   gcloud scheduler jobs create http adagio-visitor-ids-daily \
     --schedule="0 2 * * *" \
     --uri="https://REGION-PROJECT_ID.cloudfunctions.net/adagio-visitor-ids-updater" \
     --http-method=POST \
     --oidc-service-account-email="SERVICE_ACCOUNT_EMAIL"
   ```

## Function Details

### Entry Point
- **Function Name**: `adagio_visitor_ids_updater`
- **Runtime**: Python 3.9
- **Memory**: 256MB
- **Timeout**: 9 minutes
- **Trigger**: HTTP (called by Cloud Scheduler)

### Data Flow

1. **Data Retrieval**: Executes BigQuery query to get user-visitor ID pairs
2. **Data Processing**: Validates and prepares data for Firestore
3. **Database Update**: Batch updates Firestore collection
4. **Logging**: Comprehensive logging throughout the process

### Firestore Schema (Optimized for Lookup API)

The Firestore structure is optimized for fast lookups:

**Collection**: `adagio-teas-visitor-ids`
**Document ID**: `user_id` (for O(1) lookup performance)
**Document Fields**:
```json
{
  "visitor_id": "string",           // Primary field for API response
  "last_updated": "timestamp",       // For monitoring/debugging
  "source_updated_at": "string"     // For data lineage
}
```

**Lookup API Usage**:
- **Endpoint**: `GET /api/visitor-id/{user_id}`
- **Response**: `{"visitor_id": "abc123"}` or `404` if not found
- **Performance**: O(1) lookup time using document ID

### Logging

The function provides detailed logging at INFO level:
- Function start/completion
- BigQuery query execution
- Firestore update progress
- Error handling and debugging information

## Monitoring

### Cloud Logging
Monitor function execution through Cloud Logging:
```bash
gcloud logging read "resource.type=cloud_function AND resource.labels.function_name=adagio-visitor-ids-updater" --limit 50
```

### Metrics
Key metrics to monitor:
- Function execution duration
- Number of records processed
- Error rates
- BigQuery query performance

## Error Handling

The function includes comprehensive error handling for:
- BigQuery connection and query errors
- Firestore connection and update errors
- Data validation errors
- Unexpected exceptions

All errors are logged with detailed information for debugging.

## Security

- Uses IAM service accounts for authentication
- No hardcoded credentials
- Follows Google Cloud security best practices
- Firestore security rules should be configured appropriately

## Development

### Local Testing
```bash
# Install dependencies
pip install -r requirements.txt

# Test the function locally (uses default 3-day lookback)
python -c "from main import adagio_visitor_ids_updater; print(adagio_visitor_ids_updater(None))"

# Test with custom lookback period
python -c "
from main import adagio_visitor_ids_updater
import json
class MockRequest:
    def get_json(self):
        return {'lookback_days': 7}
print(adagio_visitor_ids_updater(MockRequest()))
"

# Test with environment variable
LOOKBACK_DAYS=5 python -c "from main import adagio_visitor_ids_updater; print(adagio_visitor_ids_updater(None))"
```

### Code Quality
- Follows PEP 8 style guidelines
- Comprehensive docstrings
- Type hints for better code clarity
- Error handling and logging

## Troubleshooting

### Common Issues

1. **BigQuery Permission Error**: Ensure the service account has BigQuery Data Viewer role
2. **Firestore Permission Error**: Ensure the service account has Cloud Datastore User role
3. **Timeout Errors**: Increase function timeout if processing large datasets
4. **Memory Errors**: Increase function memory allocation

### Debugging

Check Cloud Logging for detailed error messages and execution traces. The function logs all major operations and errors with timestamps.
