import json
import os
import uuid
import boto3
from datetime import datetime

s3 = boto3.client('s3')
sqs = boto3.client('sqs')

QUEUE_URL = os.environ['QUEUE_URL']
BUCKET_NAME = os.environ['BUCKET_NAME']

def handler(event, context):
    path = event.get('rawPath', '')
    method = event.get('requestContext', {}).get('http', {}).get('method', '')

    # 1. POST /reports/request -> Put message to SQS
    if method == 'POST' and '/reports/request' in path:
        report_id = str(uuid.uuid4())
        sqs.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps({'report_id': report_id})
        )
        return {
            'statusCode': 202,
            'body': json.dumps({
                'report_id': report_id,
                'message': 'Report request added to queue'
            })
        }

    # 2. GET /reports/{id} -> Get Presigned URL from S3
    elif method == 'GET' and '/reports/' in path:
        report_id = path.split('/')[-1]
        file_key = f"reports/{report_id}.json"
        
        try:
            url = s3.generate_presigned_url(
                'get_object',
                Params={'Bucket': BUCKET_NAME, 'Key': file_key},
                ExpiresIn=3600
            )
            return {
                'statusCode': 200,
                'body': json.dumps({'report_id': report_id, 'download_url': url})
            }
        except:
            return {'statusCode': 404, 'body': json.dumps({'error': 'Report not found'})}

    # 3. SQS Trigger -> Process report and save to S3
    elif 'Records' in event:
        for record in event['Records']:
            body = json.loads(record['body'])
            report_id = body['report_id']
            
            report_content = {
                "report_id": report_id,
                "status": "Completed",
                "generated_at": datetime.now().isoformat(),
                "data": "This is an automatically generated report for Variant 12 (Queue processing)"
            }
            
            s3.put_object(
                Bucket=BUCKET_NAME,
                Key=f"reports/{report_id}.json",
                Body=json.dumps(report_content),
                ContentType='application/json'
            )
            print(f"Report {report_id} successfully saved to S3")
            
    return {'statusCode': 400, 'body': 'Invalid request'}