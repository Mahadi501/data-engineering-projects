# Metadata-Driven Ingestion Framework High Level WorkFlow

**Author:** Mahad Rashid

## 1. Purpose

This document explains how the metadata-driven ingestion framework processes works through visualisations

### 1. Key Tables

- **Current Schema Format for Employer Data Ingestion:** The underlying employer table expects the incoming file to match the schema format version 4 to be ingested correctly into the table.

![Current Schema Format: ](images/current_schema_format.png)
  

  
- **Step 1: Upload file into S3 bucket** When a file a new file is uploaded into the S3 bucket by a source system, it will be trigger ingestion process by creating a SNS notification, which will be fetched by SQS queue and stored into queue for AWS lambda to consume.
  
![S3 bucket: ](images/s3_file_upload.png) 



- **Step 2: AWS Lambda Function** The AWS lambda function is connected through the Snowflake environment by storing the snowflake credentials into AWS password manager. Inline policy is created for AWS lambda to read from the SQS queue and a role has been created with permissions assigned to read the AWS stored secrets and being able to run the AWS lambda function. The AWS function will be automatically triggered with the S3 file upload and call the **INSURANCE_DEV.DBT_MTEST.SP_ORCHSTRT_METADATA_INGSTN** stored procedure inside snowflake. AWS lambda function has a layer added which contains the necassary python libraries such as snowflake-python-connector.

 ![AWS lambda function: ](images/aws_lambda_function.png)  

 

 - **Step 3: AWS Lambda Function Logs:** Once the AWS lambda is invoked it will create logs which can be seen inside AWS cloud watch. The batch_id inside the log tells what was the ingestion batch. 

   ![AWS lambda function: ](images/aws_logs.png)




- **Step 4: Comparison between incoming file and current active schema format:** The following 2 tables contain the result of the comaparison of the incoming file and current active file format. The First result is at a column level capturing details about every column, if is matched or did not match or any issues found.

  
    ![Validation Results: ](images/schema_validation_results.png)

Wrapping up the column level results to a file level tells the framework, what needs to be done with the file? Loaded, rejected, loaded with additional info etc. 

    ![File Level Validation Results: ](images/schema_validation_results_summary.png) 
   



 - **Step 5: File Load Audit Table:** This key table tells the entire journey of the incoming file from file received to being loaded/rejected. Its also beneficial to from a debugging point of view to know at which point the file ingestion failed. Employer_v4.csv file was loaded into the downstream table.

   ![Load Audit Table: ](images/load_audit_table.png)



  

 - **Step 6: Log what files have been loaded:** Its important to know what files have already been ingested into the downstream table. If a file is already ingested then, the file ingestion process will immediately skip the ingestion. The file registry table is only updated when a file is loaded into a downstream table. Incase the file ingestion failed or the file was rejected, the file can be reingested. Although snowflake stage keep a track on what file has laready been loaded into a downstream table and does not ingest it again in case the condition force = true has not been set but this second check helps prevent running of other checks such as schema validation, schema classification etc. Conclusion, file loaded already, skip the file, do not create a new batch_id for this file. Every time the main sp runs, the very first step is to check if the file has been already ingested. 


   ![Loaded File Log Table: ](images/loaded_file_registry_table.png)  

    
   
  