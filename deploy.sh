#!/bin/bash

# Adagio Visitor IDs Updater - Deployment Script
# This script deploys the Cloud Function and sets up the scheduler

set -e

# Configuration - Update these values for your project
PROJECT_ID="retail-api-397423"
REGION="us-central1"
SERVICE_ACCOUNT_EMAIL="adagio-service-account@retail-api-397423.iam.gserviceaccount.com"
FUNCTION_NAME="adagio-visitor-ids-updater"
SCHEDULER_JOB_NAME="adagio-visitor-ids-daily"

echo "🚀 Starting deployment of Adagio Visitor IDs Updater..."

# Set the project
echo "📋 Setting project to $PROJECT_ID"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo "🔧 Enabling required APIs..."
gcloud services enable cloudfunctions.googleapis.com
gcloud services enable cloudscheduler.googleapis.com
gcloud services enable bigquery.googleapis.com
gcloud services enable firestore.googleapis.com
gcloud services enable cloudbuild.googleapis.com

# Deploy the Cloud Function
echo "☁️ Deploying Cloud Function..."
gcloud functions deploy $FUNCTION_NAME \
  --runtime python312 \
  --trigger-http \
  --entry-point adagio_visitor_ids_updater \
  --source . \
  --memory 256MB \
  --timeout 540s \
  --region $REGION \
  --project $PROJECT_ID \
  --set-env-vars LOOKBACK_DAYS=3

# Get the function URL
FUNCTION_URL="https://$REGION-$PROJECT_ID.cloudfunctions.net/$FUNCTION_NAME"
echo "✅ Function deployed at: $FUNCTION_URL"

# Create Cloud Scheduler job
echo "⏰ Setting up Cloud Scheduler job..."
gcloud scheduler jobs create http $SCHEDULER_JOB_NAME \
  --schedule="0 2 * * *" \
  --uri="$FUNCTION_URL" \
  --http-method=POST \
  --oidc-service-account-email="$SERVICE_ACCOUNT_EMAIL" \
  --project=$PROJECT_ID \
  --time-zone="UTC" \
  --description="Daily job to update visitor IDs in Firestore"

echo "✅ Scheduler job created successfully"

# Test the function
echo "🧪 Testing the function..."
gcloud functions call $FUNCTION_NAME --region $REGION

echo "🎉 Deployment completed successfully!"
echo ""
echo "📊 Next steps:"
echo "1. Update the BigQuery query in main.py with your actual data source"
echo "2. Verify the service account has the required permissions"
echo "3. Test the function manually if needed"
echo "4. Monitor the logs: gcloud logging read 'resource.type=cloud_function AND resource.labels.function_name=$FUNCTION_NAME' --limit 50"
echo ""
echo "🔗 Function URL: $FUNCTION_URL"
echo "📅 Scheduler: Runs daily at 2 AM UTC"
