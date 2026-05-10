import os
import boto3
import urllib.parse
from app.logger import logger
from app.ingestion.processor import process_file

s3_client = boto3.client("s3")

def handler(event, context):
    """
    AWS Lambda entrypoint. Triggered by S3 ObjectCreated events in the raw bucket.
    """
    logger.info("Lambda invoked with event: %s", event)

    try:
        # The event can contain multiple records if multiple files were uploaded quickly
        for record in event.get('Records', []):
            bucket_name = record['s3']['bucket']['name']
            
            # The key is URL encoded by S3, so we must decode it (e.g. spaces -> + -> spaces)
            object_key = urllib.parse.unquote_plus(record['s3']['object']['key'])
            
            logger.info("Processing s3://%s/%s", bucket_name, object_key)
            
            # Extract filename and source_type from the object key
            # Assuming key format: "source_type/filename.pdf" or just "filename.pdf"
            parts = object_key.split('/')
            filename = parts[-1]
            source_type = parts[0] if len(parts) > 1 else "general"
            
            # Download file to Lambda's /tmp/ directory
            download_path = os.path.join("/tmp", filename)
            
            logger.info("Downloading to %s...", download_path)
            s3_client.download_file(bucket_name, object_key, download_path)
            
            # Run the ingestion pipeline
            # We set skip_raw_upload=True because the file is ALREADY in the raw S3 bucket!
            logger.info("Starting process_file for %s", filename)
            result = process_file(
                file_path=download_path,
                filename=filename,
                source_type=source_type,
                skip_raw_upload=True,
                force=False
            )
            
            logger.info("Processing result: %s", result)
            
            # Clean up the local temp file to avoid filling up Lambda's /tmp storage
            if os.path.exists(download_path):
                os.remove(download_path)
                
        return {
            "statusCode": 200,
            "body": "Successfully processed S3 event records."
        }
        
    except Exception as e:
        logger.exception("Lambda ingestion failed: %s", e)
        # Raising the exception ensures Lambda marks this invocation as failed,
        # which allows S3 Event Notifications to send it to a DLQ (if configured) or retry.
        raise e
