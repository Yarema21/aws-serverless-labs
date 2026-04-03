import json
import os
import uuid
import boto3
import base64
from datetime import datetime

# Клієнти створюються ПОЗА handler (фаза INIT) для швидкості
s3 = boto3.client('s3')
sqs = boto3.client('sqs')
textract = boto3.client('textract') # AI-сервіс для Варіанту 12

QUEUE_URL = os.environ['QUEUE_URL']
BUCKET_NAME = os.environ['BUCKET_NAME']

def handler(event, context):
    path = event.get('rawPath', '')
    method = event.get('requestContext', {}).get('http', {}).get('method', '')

    # Обгортаємо виклик у try/except для стабільності (Graceful degradation)
    try:
        # 1. НОВИЙ ЕНДПОІНТ: POST /reports/scan (Лабораторна 5)
        if method == 'POST' and '/reports/scan' in path:
            body = json.loads(event.get('body', '{}'))
            image_b64 = body.get('image', '')
            
            if not image_b64:
                return {'statusCode': 400, 'body': json.dumps({'error': 'No image provided'})}

            # Декодуємо картинку та зберігаємо в S3 (проміжне сховище)
            image_bytes = base64.b64decode(image_b64)
            scan_id = str(uuid.uuid4())
            file_key = f"scans/{scan_id}.jpg"
            s3.put_object(Bucket=BUCKET_NAME, Key=file_key, Body=image_bytes)

            # Викликаємо Textract для розпізнавання тексту
            response = textract.detect_document_text(
                Document={'S3Object': {'Bucket': BUCKET_NAME, 'Name': file_key}}
            )

            # Витягуємо розпізнаний текст по рядках
            detected_text = " ".join([
                block['Text'] for block in response['Blocks'] 
                if block['BlockType'] == 'LINE'
            ])

            # Відправляємо результат у чергу SQS
            sqs.send_message(
                QueueUrl=QUEUE_URL,
                MessageBody=json.dumps({
                    'report_id': scan_id,
                    'scan_result': detected_text,
                    'status': 'OCR_COMPLETED'
                })
            )

            return {
                'statusCode': 201,
                'body': json.dumps({
                    'report_id': scan_id,
                    'detected_text': detected_text,
                    'message': 'AI analysis complete and queued'
                })
            }

        # 2. POST /reports/request (Стара логіка Лаб. 4)
        elif method == 'POST' and '/reports/request' in path:
            report_id = str(uuid.uuid4())
            sqs.send_message(
                QueueUrl=QUEUE_URL,
                MessageBody=json.dumps({'report_id': report_id})
            )
            return {
                'statusCode': 202,
                'body': json.dumps({'report_id': report_id, 'message': 'Report queued'})
            }

        # 3. GET /reports/{id} (Стара логіка Лаб. 4)
        elif method == 'GET' and '/reports/' in path:
            report_id = path.split('/')[-1]
            file_key = f"reports/{report_id}.json"
            url = s3.generate_presigned_url(
                'get_object',
                Params={'Bucket': BUCKET_NAME, 'Key': file_key},
                ExpiresIn=3600
            )
            return {
                'statusCode': 200,
                'body': json.dumps({'report_id': report_id, 'download_url': url})
            }

        # 4. ОБРОБКА SQS (Trigger)
        elif 'Records' in event:
            for record in event['Records']:
                record_body = json.loads(record['body'])
                r_id = record_body.get('report_id')
                data_text = record_body.get('scan_result', "Standard report")
                
                report_content = {
                    "report_id": r_id,
                    "status": "Completed",
                    "generated_at": datetime.now().isoformat(),
                    "data": data_text
                }
                
                s3.put_object(
                    Bucket=BUCKET_NAME,
                    Key=f"reports/{r_id}.json",
                    Body=json.dumps(report_content)
                )
            return {'statusCode': 200}

    except Exception as e:
        print(f"ERROR: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Processing failed', 'details': str(e)})
        }

    return {'statusCode': 400, 'body': json.dumps({'error': 'Invalid request'})}