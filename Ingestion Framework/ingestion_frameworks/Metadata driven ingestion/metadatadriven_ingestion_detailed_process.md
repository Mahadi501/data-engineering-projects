# Metadata-Driven Ingestion Framework

**Author:** Mahad Rashid

## 1. Purpose

This document explains how the metadata-driven ingestion framework processes incoming files from an AWS S3 bucket through to successful ingestion or rejection in Snowflake.

It describes:

- The end-to-end architecture and event-driven workflow.
- The orchestration stored procedure and the supporting procedures it calls.
- The responsibilities, inputs, processing logic and outputs of each stored procedure.
- The metadata tables used to validate, classify and audit incoming files.
- The audit lifecycle for successful and unsuccessful ingestion attempts.

The framework is designed to validate incoming file structures against a schema registry, identify schema drift, determine the appropriate action and generate the column mapping required for ingestion. This helps prevent unexpected source-file changes from silently introducing incorrect data into downstream tables.

## 2. Solution Architecture

The ingestion process is initiated when a new file is uploaded to Amazon S3.

```text
Amazon S3
   |
   v
Amazon SNS
   |
   v
Amazon SQS
   |
   v
AWS Lambda
   |
   v
Snowflake metadata-driven workflow
   |
   v
File validation -> Schema validation -> Schema classification
   |
   v
Generate dynamic load mapping
   |
   v
Load file or reject file
   |
   v
Update audit and relevant downstream tables
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| Amazon S3 | Stores incoming source files |
| Amazon SNS | Publishes a notification when a file is uploaded |
| Amazon SQS | Receives and holds the notification until it is consumed |
| AWS Lambda | Processes the event and invokes the Snowflake orchestration procedure |
| Snowflake stored procedures | Validate, classify and load the incoming file |
| Metadata and audit tables | Store schema comparison results, file-level decisions and ingestion history |

## 3. End-to-End Metadata-Driven Workflow

The main orchestration procedure,

`INSURANCE_DEV.DBT_MTEST.SP_ORCHSTRT_METADATA_INGSTN`

coordinates the ingestion process by calling the following supporting stored procedures in sequence:

1. **File validation** — `INSURANCE_DEV.DBT_MTEST.FILE_VALIDATOR`
2. **Schema validation** — `INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATOR`
3. **Schema classification** — `INSURANCE_DEV.DBT_MTEST.SCHEMA_CLASSIFIER`
4. **Dynamic load mapping generation** — `INSURANCE_DEV.DBT_MTEST.SP_GENERATE_LOAD_MAPPING`

The overall process is:

```text
SP_ORCHSTRT_METADATA_INGSTN
             |
             v
       FILE_VALIDATOR
             |
             v
      SCHEMA_VALIDATOR
             |
             v
      SCHEMA_CLASSIFIER
             |
             v
  SP_GENERATE_LOAD_MAPPING
             |
             v
     Load file or reject
             |
             v
 Update audit and downstream tables
```

The dynamic mapping procedure is only required when the file-level classification permits ingestion. If the file is rejected during classification, the framework does not generate a load mapping or proceed with the data load.

---

# 4. Stored Procedure Design

## 4.1 File Validation

**Stored procedure:** `INSURANCE_DEV.DBT_MTEST.FILE_VALIDATOR`

### Purpose

The file validation procedure performs initial checks on the incoming file to determine whether it is accessible and readable, and whether schema validation can proceed.

### Inputs

| Parameter | Description |
|---|---|
| `FILE_PATH` | Location of the incoming file on the external stage |
| `FILE_FORMAT_NAME` | File format used to read the CSV file and parse its header |

### Processing logic

The procedure checks whether the incoming file can be accessed and whether its contents can be read.

The validation checks include:

- Confirming that the supplied file path exists.
- Checking whether the incoming file is empty (zero bytes).
- Checking whether Snowflake can read the file header and infer its schema.

These checks determine whether the file is suitable for the next stage of the ingestion workflow.

### Output

The procedure returns a `VARCHAR` describing the validation result.

| Return value | Meaning |
|---|---|
| `FILE VALIDATION SUCCESS` | File validation completed successfully; schema validation can proceed |
| `FAILED - file path not found` | The supplied file path could not be found or accessed |
| `FAILED - incoming file is empty (0 bytes)` | The incoming file is empty |
| `FAILED - unable to read schema` | No schema information could be read from the file |

If the procedure returns anything other than `FILE VALIDATION SUCCESS`, the orchestration procedure does not proceed to schema validation.

## 4.2 Schema Validation

**Stored procedure:** `INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATOR`

### Purpose

The schema validation procedure compares the header of the incoming file, which has passed file validation, against the active schema definition for the corresponding source in the schema registry.

It identifies schema differences such as:

- New columns added to the incoming file.
- Columns missing from the incoming file.
- Changes to column data types.
- Changes to column positions.
- Potentially renamed columns.

### Inputs

| Parameter | Description |
|---|---|
| `FILE_PATH` | Location of the incoming file on the external stage |
| `SOURCE_TYPE` | Data entity associated with the incoming file, such as `EMPLOYER` or `CUSTOMER` |
| `BATCH_ID` | Unique ingestion batch identifier generated at the start of the process by `SP_ORCHSTRT_METADATA_INGSTN` |
| `FILE_FORMAT` | File format used to read the CSV file and parse its header |

### Processing logic

The procedure compares the incoming file header with the active schema information stored in the schema registry.

The comparison is performed at the column level. The results identify whether each expected or incoming column is matched, mismatched, missing, added or potentially renamed.

### Output

The procedure writes its column-level validation results to:

`INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATION_RESULTS`

Two important output columns are:

| Column | Description |
|---|---|
| `MAPPING_STATUS` | Describes the comparison result for a column |
| `COLUMN_MAPPING_STATUS` | Indicates whether the column mapping passed or failed |

The documented `MAPPING_STATUS` values include:

- `Column Matched`
- `Column Type Mismatched`
- `Column Renamed`
- `Column Position Mismatched`
- `Column Added`

`COLUMN_MAPPING_STATUS` contains:

- `Passed`
- `Failed`

A column is marked as `Passed` when its mapping status is `Column Matched`; other mapping statuses are marked as `Failed`.

## 4.3 Schema Classification

**Stored procedure:** `INSURANCE_DEV.DBT_MTEST.SCHEMA_CLASSIFIER`

### Purpose

The schema validator produces results at the individual column level. Those results do not, by themselves, provide a single decision about whether the entire incoming file should be ingested.

The schema classifier consolidates the column-level results into a file-level decision.

### Inputs

| Parameter | Description |
|---|---|
| `SOURCE` | Data entity associated with the incoming file, such as `EMPLOYER` or `CUSTOMER` |
| `BATCH_ID` | Unique ingestion batch identifier generated by `SP_ORCHSTRT_METADATA_INGSTN` |

### Processing logic

The procedure evaluates the column-level results produced by the schema validator and determines the appropriate action for the entire file.

This ensures that ingestion decisions are made consistently using the defined schema validation outcomes.

### Output

The file-level results are written to:

`INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATION_SUMMARY`

The `ACTION` column contains the final classification.

| Action | Meaning |
|---|---|
| `load` | File can proceed to ingestion |
| `load_with_position_mismatch_warning` | File can be loaded, with a column-position mismatch warning |
| `reject_column_missing` | File is rejected because an expected column is missing |
| `reject_data_type_mismatch` | File is rejected because a column data type does not match |
| `reject_column_renamed` | File is rejected because a potential column rename requires review |
| `load_with_warning_new_column_found` | File can be loaded, with a warning that a new column was found |

The action selected by the classifier determines whether the framework proceeds to mapping generation and ingestion or rejects the file.

## 4.4 Dynamic Load Mapping Generation

**Stored procedure:** `INSURANCE_DEV.DBT_MTEST.SP_GENERATE_LOAD_MAPPING`

### Purpose

The dynamic load mapping procedure generates the column mapping required to load the incoming file into its downstream target table.

In a conventional `COPY INTO` statement, column mappings are often hardcoded. For example:

```sql
$1 AS EMPLOYER_ID,
$2 AS ABN,
$3 AS EMPLOYER_NAME
```

Hardcoding the source positions defeats the dynamic nature of the metadata-driven framework.

Instead, this procedure uses the batch-specific schema validation results to generate the required mapping dynamically.

### Inputs

| Parameter | Description |
|---|---|
| `P_BATCH_ID` | Unique ingestion batch identifier for the incoming file |
| `P_SOURCE_NAME` | Source entity associated with the incoming file |

### Processing logic

The procedure uses the file-level action stored in `SCHEMA_VALIDATION_SUMMARY` to determine whether a load mapping should be generated.

Mapping generation takes place only when the file-level action permits ingestion, including:

- `load`
- `load_with_position_mismatch_warning`
- `load_with_warning_new_column_found`

For actions that reject the file, a mapping is not generated because the file will not be ingested.

The procedure uses the batch-specific column-level validation results to determine the appropriate source positions and target column names.

### Output

The procedure uses `LISTAGG(mapping_code, ', ')` to combine individual column mappings into one comma-separated mapping string.

Example output:

```sql
$1 AS EMPLOYER_ID,
$2 AS ABN,
$3 AS EMPLOYER_NAME,
$4 AS INDUSTRY,
$5 AS REGION,
$7 AS EMPLOYEE_COUNT,
$10 AS EFFECTIVE_DATE,
$11 AS LAST_UPDATED_DATE
```

The generated mapping is returned through a `VARCHAR` variable and passed back to the main orchestration procedure, `SP_ORCHSTRT_METADATA_INGSTN`.

The orchestration procedure can then use this mapping when constructing the downstream load statement.

---

# 5. Supporting Metadata and Audit Tables

The framework relies on metadata tables to store schema definitions, column-level validation results, file-level decisions and the lifecycle of each ingestion attempt.

## 5.1 Schema Validation Results

**Table:** `INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATION_RESULTS`

### Purpose

This table stores the column-level comparison results between:

- The incoming file header.
- The active schema definition in the schema registry.

The comparison is performed in both directions:

1. Active schema to incoming file header.
2. Incoming file header to active schema.

This allows the framework to identify both missing columns in the incoming file and additional columns that have appeared in the source file.

### Potential renamed-column detection

To identify whether a mismatched column could be a renamed column, the framework uses Snowflake's `JAROWINKLER_SIMILARITY()` function.

For example:

- `EMPLOYER_NAME` and `EMPLOYER_NM` may produce a high similarity score.
- `EMPLOYER_NAME` and `BRANCH_NAME` may produce a much lower similarity score.

However, a high similarity score does not necessarily mean that one column has been renamed to another.

For example, `ADDRESS_1` and `ADDRESS_2` may be two separate attributes rather than a renamed column.

For this reason, the framework flags potential renames for further review instead of automatically treating them as equivalent. This reduces the risk of incorrectly mapping two distinct business attributes.

### Important columns

| Column | Description |
|---|---|
| `MAPPING_STATUS` | Column comparison result |
| `COLUMN_MAPPING_STATUS` | Pass/fail result for the column mapping |

Documented `MAPPING_STATUS` values:

- `Column Matched`
- `Column Type Mismatched`
- `Column Renamed`
- `Column Position Mismatched`
- `Column Added`

`COLUMN_MAPPING_STATUS` values:

- `Passed`
- `Failed`

## 5.2 Schema Validation Summary

**Table:** `INSURANCE_DEV.DBT_MTEST.SCHEMA_VALIDATION_SUMMARY`

### Purpose

This table stores the consolidated file-level results produced by the schema classifier.

While `SCHEMA_VALIDATION_RESULTS` contains column-level outcomes, `SCHEMA_VALIDATION_SUMMARY` provides the final decision for the entire incoming file.

### Important column

The `ACTION` column stores the file-level decision.

Possible values:

- `load`
- `load_with_position_mismatch_warning`
- `reject_column_missing`
- `reject_data_type_mismatch`
- `reject_column_renamed`
- `load_with_warning_new_column_found`

The orchestration procedure uses this action to determine whether the file should proceed to dynamic mapping generation and ingestion or be rejected.

## 5.3 Schema Registry

**Table:** `INSURANCE_DEV.DBT_MTEST.SCHEMA_REGISTRY_TABLE`

### Purpose

The schema registry stores the historical schema definitions for all supported sources.

It contains the following important fields:

- `EFFECTIVE_FROM_DATE`
- `EFFECTIVE_TO_DATE`
- `CURRENT_FLAG`

These fields identify the effective period of each schema version and indicate which schema definition is currently active.

At any given point, only one schema version for a source should have:

```text
CURRENT_FLAG = 'Y'
```

### Why retain historical schema versions?

Retaining previous schema definitions allows the framework to answer historical questions about source-file structures.

For example:

- If an employer file was ingested on `2017-09-01`, which schema version was active at that time?
- Was the incoming file structure valid against the schema definition effective on that date?
- Were there any differences between the historical schema definition and the incoming file?

This provides historical traceability and supports investigation of past ingestion outcomes.

## 5.4 Audit Table

**Table:** `INSURANCE_DEV.DBT_MTEST.AUDIT_TABLE`

### Purpose

The audit table records the lifecycle of each incoming file, from the time it is received through to successful loading or rejection.

If ingestion fails, the audit table helps identify the stage at which the failure occurred.

This provides a central source for debugging and tracing the ingestion process.

---

# 6. Ingestion Lifecycle and Audit Examples

The audit table captures the progression of an incoming file through the metadata-driven workflow.

The following examples illustrate the documented lifecycle for successful and unsuccessful ingestion scenarios.

## 6.1 Successful Ingestion

A successful ingestion follows this sequence:

```text
file_received
      |
      v
file_validated
      |
      v
schema_validated
      |
      v
loading
  or load_with_position_mismatch_warning
  or load_with_warning_new_column_found
      |
      v
mapping_generated
      |
      v
loaded
```

After the process completes, the orchestration procedure returns a message containing the batch ID:

```text
metadata ingestion process completed - check audit table for batch_id: <BATCH_ID>
```

The batch ID can be used to inspect the corresponding audit and validation records.

## 6.2 Rejected: File Validation Failure

If the incoming file fails file validation, the process follows this sequence:

```text
file_received
      |
      v
file_validation_failed
```

The orchestration procedure returns:

```text
Ingestion Failed - Check audit table for batch_id: <BATCH_ID>
```

Examples of file validation failures include:

- File path not found.
- Incoming file is empty.
- Unable to read the file schema.

Schema validation is not performed when file validation fails.

## 6.3 Rejected: Missing Column

If schema validation identifies a missing required column and the classifier determines that the file must be rejected, the lifecycle is:

```text
file_received
      |
      v
file_validated
      |
      v
schema_validated
      |
      v
reject_column_missing
```

The orchestration procedure returns:

```text
metadata ingestion process completed - check audit table for batch_id: <BATCH_ID>
```

## 6.4 Rejected: Data Type Mismatch

If an incoming column has a data type that does not match the active schema definition, the lifecycle is:

```text
file_received
      |
      v
file_validated
      |
      v
schema_validated
      |
      v
reject_data_type_mismatch
```

The orchestration procedure returns:

```text
metadata ingestion process completed - check audit table for batch_id: <BATCH_ID>
```

## 6.5 Rejected: Potential Column Rename

If the framework identifies a potential column rename that requires review, the lifecycle is:

```text
file_received
      |
      v
file_validated
      |
      v
schema_validated
      |
      v
reject_column_renamed
```

The orchestration procedure returns:

```text
metadata ingestion process completed - check audit table for batch_id: <BATCH_ID>
```

Potential renames are flagged rather than automatically mapped, helping prevent incorrect mappings between distinct business attributes.

## 6.6 Failed: Unknown Ingestion Issue

If an unexpected issue occurs during ingestion, the documented lifecycle is:

```text
file_received
      |
      v
file_validated
      |
      v
schema_validated
      |
      v
Failed - Unknown reason
```

The orchestration procedure returns:

```text
metadata ingestion process completed - check audit table for batch_id: <BATCH_ID>
```

The audit record can then be used to investigate the stage at which the unexpected issue occurred.

---

# 7. Key Design Principles

The framework brings together several important data engineering principles:

| Principle | How it is applied |
|---|---|
| Metadata-driven processing | Schema definitions and validation results determine how files are processed |
| Schema drift detection | Incoming file headers are compared against the active schema registry |
| Source-to-target abstraction | Dynamic mappings reduce reliance on hardcoded source column positions |
| Separation of responsibilities | File validation, schema validation, classification and mapping generation are handled by separate procedures |
| Auditability | Each ingestion attempt is tracked through its lifecycle in the audit table |
| Controlled schema evolution | New columns and potential renames are handled according to defined classification outcomes |
| Batch traceability | A unique batch ID links the results across validation, summary and audit tables |

## 8. Summary

The metadata-driven ingestion framework introduces a structured validation and decision-making process before incoming files are loaded into downstream Snowflake tables.

The orchestration procedure coordinates four main stages:

1. **File validation** ensures that the incoming file exists, is not empty and can be read.
2. **Schema validation** compares the incoming file structure against the active schema registry and records column-level results.
3. **Schema classification** consolidates the column-level results into a file-level ingestion decision.
4. **Dynamic load mapping generation** creates the source-to-target column mapping required for ingestion when the file is eligible to be loaded.

The supporting metadata tables provide visibility into schema differences, ingestion decisions and historical file-processing outcomes. The audit table records the file lifecycle and helps identify where failures occur.

Together, these components provide a metadata-driven approach to handling schema drift, reducing hardcoded mappings and improving the traceability and control of file ingestion into Snowflake.
