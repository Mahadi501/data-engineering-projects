import json
import boto3
import snowflake.connector
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)
secrets_client = boto3.client("secretsmanager")

def get_snowflake_credentials():

    response = secrets_client.get_secret_value(
        SecretId="prod/snowflake/credentials"
    )

    return json.loads(response["SecretString"])


def lambda_handler(event, context):

    conn = None

    try:
        # Retrieve Snowflake credentials
        credentials = get_snowflake_credentials()

        # Establish connection
        conn = snowflake.connector.connect(
            account=credentials["account"],
            user=credentials["user"],
            password=credentials["password"],
            warehouse=credentials["warehouse"],
            database=credentials["database"],
            schema=credentials["schema"],
            role=credentials["role"]
        )
        logger.info("Successfully connected to Snowflake!")


    except Exception as e:
        print("Snowflake connection failed:", str(e))
        raise
    try: 

        database= credentials["database"]
        schema= credentials["schema"]
        stage_name = 'EMPLOYER_STAGE_S3'
        source_name = 'employer'
        infer_schema_file_format = 'INSURANCE_DEV.DBT_MTEST.CSV_LOADER2'
        file_format = 'INSURANCE_DEV.DBT_MTEST.CSV_LOADER'

        for record in event['Records']:

            # Step 1: Parse SQS body
            sns_message = json.loads(record['body'])

            # Step 2: Parse SNS Message
            s3_event = json.loads(sns_message['Message'])

            # Step 3: Process S3 records
            if 'Records' not in s3_event:
                logger.info("No S3 records found. Skipping message.")
                continue

        for s3_record in s3_event['Records']:

            # Step 4: Extract file information
            bucket_name = s3_record['s3']['bucket']['name']
            object_key = s3_record['s3']['object']['key']
            file_size = s3_record['s3']['object']['size']

            logger.info(f"Bucket: {bucket_name}")
            logger.info(f"Object Key: {object_key}")
            logger.info(f"File Size: {file_size}")

            # Extract filename
            file_name = object_key.replace('bronze/','')

            # create a cursor object
            cursor = conn.cursor()
            
            file_name = f"@{database}.{schema}.{stage_name}/{file_name}"

            print(f"File Name: {file_name}")
            print(f"Source Name: {source_name}")
            print(f"Infer Schema File Format: {infer_schema_file_format}")
            print(f" File Format: {file_format}")
            sql = """
                CALL INSURANCE_DEV.DBT_MTEST.SP_ORCHSTRT_METADATA_INGSTN(
                    %s, %s, %s, %s
                )
            """
            
            cursor.execute(
            sql,
                (
                file_name,
                source_name,
                infer_schema_file_format,
                file_format
                )
            )
            result = cursor.fetchone()[0] 
            logging.info(result)
            return result
    except Exception as e:
        logger.info("Unable to extract SQS message", str(e))
        raise        

    finally:
        if conn:
            conn.close()