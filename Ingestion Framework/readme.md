# Comparing Data Ingestion Approaches in Snowflake

**Author:** Mahad Rashid

## 1. Overview

This project focuses on designing and developing a **Metadata-driven Data Ingestion Framework** in Snowflake to manage schema drift and improve the reliability, consistency and maintainability of file-based data ingestion. The framework ingests source files stored in AWS S3 and validates their structures against centrally maintained metadata before loading data into downstream Snowflake tables.

Rather than relying on hardcoded column positions or fixed source-to-target mappings, the framework uses a schema registry and metadata tables to identify changes in incoming files and determine how each change should be handled. This includes detecting column reordering, newly added or missing columns, potential column renaming and changes to column attributes such as data types. Based on configurable ingestion rules, the framework can proceed with ingestion, record an informational event, flag a change for review or reject a file that does not meet the expected schema requirements.

The project also explores and compares conventional Snowflake ingestion techniques:
1) positional-based Ingestion
2) Match by column name Ingestion
3) VARIANT-based loading

It understand their behaviour and limitations when source schemas evolve. These experiments provide the rationale for adopting a metadata-driven approach and help demonstrate the risks of relying on ingestion success alone as an indicator of data quality.

## 2. Project Objectives

The primary objective is to build a reusable, metadata-driven ingestion framework that can detect, manage and respond to schema drift in source files before data is loaded into downstream Snowflake tables.

The project aims to achieve the following: 
- **Schema validation:** Read incoming file headers and compare them with the expected structure maintained in a central schema registry.
- **Schema drift detection:** Identify changes such as column reordering, newly added columns, missing columns, potential column renaming and changes to column attributes.
- **Rule-based handling:** Apply defined ingestion rules to determine whether a file should be loaded, logged for information, flagged for review or rejected.
- **Dynamic column mapping:** Generate source-to-target column mappings from metadata rather than relying on hardcoded column positions or table-specific ingestion logic.
- **Data quality protection:** Prevent or flag potentially incorrect loads caused by schema changes, missing attributes or unintended column mappings.
- **Auditability and traceability:** Record validation outcomes, detected schema changes and ingestion results in metadata and audit tables to support debugging and monitoring.
- **Reusable ingestion:** Separate ingestion logic from individual source and target structures so the framework can support multiple datasets with minimal changes to its core processing logic.
- **Event-driven orchestration:** Automate file processing by using AWS S3 events, SNS, SQS and Lambda to invoke the Snowflake ingestion workflow when new files arrive.
- **Approach evaluation:** Compare positional-based, column name-based and VARIANT-based ingestion to understand their strengths and limitations and establish why metadata-driven validation is valuable.

The intended outcome is a more controlled and maintainable ingestion process in which schema changes are detected and handled deliberately, reducing the risk of silent data quality issues reaching downstream reporting and analytics.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Snowflake | Data ingestion, storage and transformation |
| AWS S3 | Storage for source files |
| AWS Lambda | Orchestrates the Snowflake stored procedure automatically when a file is uploaded to S3 |
| AWS SNS | Generates notifications when a file is uploaded to S3 |
| AWS SQS | Receives SNS notifications and holds messages until consumed by AWS Lambda |
| AWS IAM | Authentication and access management between AWS services and Snowflake |
| AWS Secrets Manager | Securely stores Snowflake credentials |
| AWS IAM Roles | Provides AWS Lambda with the permissions required to execute its operations |
| AWS CloudWatch | Captures and stores AWS Lambda logs |
| Git / GitHub | Source control and project documentation |

## 4. Skills Demonstrated

### 4.1 Snowflake Skills

- External stages
- Dynamic SQL
- Stored procedures
- Schema registry development
- Metadata table development
- Audit table implementation for debugging and traceability
- Dynamic mapping generation for data loading
- Schema evolution detection
- Metadata-driven ingestion

### 4.2 Platform Engineering Concepts

- Event-driven architecture
- Idempotency
- Schema drift detection
- Metadata-driven ingestion
- Orchestration
- Auditability
- Source-to-target abstraction

---

## 5. AWS S3 and Snowflake Connectivity

Source files are stored in an AWS S3 bucket and accessed through a Snowflake external stage.

For this demonstration, AWS IAM user credentials are used to establish connectivity between Snowflake and S3.

This approach is functional but is not recommended for production environments, as it relies on long-lived access keys and secret keys.

The preferred production approach is to use a Snowflake Storage Integration with an AWS IAM role.

Due to configuration limitations encountered during this experiment, IAM user credentials were used instead.

For further information, refer to the official Snowflake documentation:

- Configuring an AWS S3 Storage Integration
- Configuring AWS IAM User Credentials

---

# 6. Comparing File Ingestion Approaches

## 6.1 Positional-Based Data Ingestion

### How It Works

Positional-based ingestion maps source file columns to target table columns using positional references such as `$1`, `$2`, `$3`, and so on.

This approach assumes that the source file maintains a consistent column order across different file versions.

### Advantages

- Simple to implement.
- Requires minimal configuration.
- Suitable when source file structures are stable and predictable.

### Disadvantages

- Highly dependent on the source column order.
- Changes to the source file structure can result in incorrect column mapping.
- Does not automatically detect whether a source column has been added, removed or repositioned.
- Can introduce silent data quality issues when Snowflake performs implicit data type conversions.

### Experiment: Impact of Schema Changes

During testing, I introduced a new column, `OFFICES_COUNT`, at position 8 in the source CSV file.

Previously, position 8 contained `EFFECTIVE_DATE`. However, the original `COPY INTO` statement was not updated and continued mapping position `$8` to the target `EFFECTIVE_DATE` column.

The new source file contained the numeric value `12` at position `$8`.

Instead of rejecting the record, Snowflake implicitly converted the numeric value into a timestamp:

| Source value | Target value |
|---|---|
| `12` | `1970-01-01 00:00:12.000` |

The `COPY INTO` operation completed successfully without reporting a loading error, despite the data being mapped incorrectly.

This highlighted an important limitation:

> A successful COPY operation does not necessarily mean that the data has been loaded correctly.

The experiment demonstrated that positional-based ingestion is vulnerable to schema drift, particularly when columns are added, removed or reordered.

**Additional observation:**

Depending on how positional-based ingestion is implemented, the behaviour can differ:

- If the source column positions are dynamically inferred, adding a new column may result in an error.
- If the `COPY INTO` statement explicitly maps only positions `$1` to `$6`, an incoming file containing seven columns may still load successfully, with the seventh column ignored.

### Code Reference

`traditional_copy_into.sql`

---

## 6.2 Match by Column Name Data Ingestion

### How It Works

With column name-based ingestion, there is no need to hardcode the position of each source column against its corresponding target column.

Snowflake identifies the positions of the incoming columns and automatically maps them to the underlying target table columns based on their names.

This approach uses `MATCH_BY_COLUMN_NAME` in the `COPY INTO` statement.

### Advantages

- Simple to implement.
- Requires minimal configuration.
- Suitable when source column names remain consistent but their positions may change.
- Can handle additional columns in incoming files by ignoring columns that do not exist in the target table.

### Disadvantages

- Additional metadata columns cannot be dynamically created during ingestion if they are not present in the incoming file.
- The file format must have `PARSE_HEADER = TRUE`; otherwise, ingestion using column name matching is not possible.
- If the total number of columns changes, ingestion can return an error unless `ERROR_ON_COLUMN_COUNT_MISMATCH` is set to `FALSE`.
- If a required source column is missing, Snowflake can proceed with ingestion and populate the corresponding target column with `NULL` values.

**Important:** This last behaviour can introduce serious downstream data quality issues. A successful ingestion does not necessarily mean that all required source columns were present.

### Experiment: Impact of Schema Changes

I tested the following scenarios:

| Scenario | Result |
|---|---|
| Reordered existing columns while keeping the same number of columns | Ingestion completed successfully, and the data was mapped correctly. |
| Added a new column to the incoming file | The additional column was ignored, and the existing columns were loaded successfully. |
| Removed a column required by the target table | Ingestion proceeded with `NULL` values populated for the missing column. |

The third scenario is particularly concerning because the missing column could contain critical information required for business reporting.

An error could potentially be raised if the corresponding target table column is defined as `NOT NULL`.

### Conclusion

Column name-based ingestion solves the problem of column reordering because Snowflake maps columns using their names rather than their positions.

However, it has limitations:

- It does not provide the flexibility to generate additional metadata columns during ingestion.
- Missing source columns can result in `NULL` values being loaded into the target table.
- This can introduce downstream data quality issues if important business attributes are missing.

### Code Reference

`match_by_cols_name.sql`

---

## 6.3 Variant-Based Data Ingestion

### How It Works

Variant-based ingestion uses `OBJECT_CONSTRUCT` to create a key-value object from the incoming file columns.

For example, consider a source file containing three columns:

```text
name, place, animal
```

The incoming values can be mapped into a VARIANT object using:

```sql
OBJECT_CONSTRUCT(
    'name',  $1,
    'place', $2,
    'thing', $3
)
```

If there is a possibility that the incoming file may contain an additional one or two columns, these can also be accommodated using `OBJECT_CONSTRUCT_KEEP_NULL`:

```sql
OBJECT_CONSTRUCT_KEEP_NULL(
    'name',           $1,
    'place',          $2,
    'thing',          $3,
    'extra_column1',  $4,
    'extra_column2',  $5
)
```

If the incoming file contains only three columns, `extra_column1` and `extra_column2` will be populated with `NULL`.

Once the data has been loaded into a VARIANT object, downstream tables can extract the required attributes and rename columns as needed.

### Advantages

- **Schema flexibility:** The raw ingestion layer can accommodate optional fields and variations in incoming file structures, provided the expected positional mappings are handled.
- **Metadata capture:** Additional metadata columns can be captured during ingestion, such as file name, load timestamp, batch ID and file row number.
- **Separation of ingestion and transformation:** Raw data can be retained in a VARIANT column, allowing downstream models to handle business-specific transformations independently.
- **Reduced coupling:** Changes to downstream business logic do not necessarily require changes to the raw ingestion table.

### Disadvantages

- **Increased complexity:** The implementation is more complicated than conventional column-based ingestion.
- **Downstream schema dependency:** Successful raw ingestion does not guarantee successful downstream processing. For example, if a downstream model expects `employee_id` to exist but the incoming file does not contain it at the expected position, the downstream transformation may fail or produce incorrect results.
- **Positional dependency:** When using `$1`, `$2`, `$3`, and so on, changes to the order of incoming CSV columns can result in incorrect attribute mappings.
- **Explicit mapping maintenance:** New columns must be accounted for in the object construction logic if they need to be retained.

### Experiment: Impact of Schema Changes

I tested the following scenarios:

1. **Changed the order of existing columns:** The data was successfully loaded into the VARIANT column without an ingestion error. However, the downstream table failed because it expected the date column at a particular position.
2. **Loaded a file containing only one column:** Ingestion proceeded, and all the remaining expected columns were populated with `NULL` values.

### Conclusion

Variant-based ingestion provides flexibility at the raw ingestion layer by separating the initial data load from downstream transformations.

However, it does not automatically solve schema drift. The positional mapping used to construct the VARIANT object can still introduce incorrect attribute mappings when the source file structure changes.

---

## 6.4 Production-Grade: Metadata-Driven Data Ingestion

### How It Works

Metadata-driven ingestion introduces a validation layer before loading data into downstream tables.

Instead of directly loading incoming files, the framework first compares the source file structure against a predefined schema registry.

The general process is:

```text
New File Arrives
       |
       v
Read File Header
       |
       v
Read Schema Registry
       |
       v
Compare File Header with Schema Registry
       |
       v
Identify Column and Attribute Changes
       |
       v
Determine Appropriate Action
       |
       v
Load File / Log Issue / Reject File
```

### Schema Registry

The schema registry is a predefined metadata table that stores the expected structure of each source.

For example:

| Source | Position | Column Name |
|---|---:|---|
| Employer | 1 | EMPLOYER_ID |
| Employer | 2 | ABN |
| Employer | 3 | STATE |

The incoming file header is read and compared against the corresponding schema registry entries.

The framework then identifies changes in column names, positions and other relevant attributes.

### Examples of Schema Changes and Actions

**1. Column Reordering**

Schema registry:

```text
EMPLOYER_ID | EMPLOYER_NAME | STATE
```

Incoming file:

```text
STATE | EMPLOYER_ID | EMPLOYER_NAME
```

Comparison result: Column names match, but their positions have changed.

Action: Allow ingestion and raise an informational message.

**2. New Column Added**

Schema registry:

```text
EMPLOYER_ID | EMPLOYER_NAME | STATE
```

Incoming file:

```text
EMPLOYER_ID | EMPLOYER_NAME | STATE | PHONE
```

Comparison result: A new column, `PHONE`, has been identified.

Possible action: Allow ingestion, log the change and handle schema evolution according to the defined ingestion rules.

**3. Column Renamed**

Schema registry:

```text
EMPLOYER_ID | EMPLOYER_NAME | STATE
```

Incoming file:

```text
EMPLOYER_ID | EMPLOYER_FULL_NAME | STATE
```

Comparison result: `EMPLOYER_NAME` is missing, and a potential renamed column, `EMPLOYER_FULL_NAME`, has been identified.

Action: Flag the change for review and do not ingest the file.

### Schema Evolution Rules

The ingestion rules can be documented and maintained in:

`schema_evolution.md`

This allows the framework to apply consistent actions when different types of schema changes are detected.

### Advantages

1. Handles ingestion correctly even when column positions change.
2. Handles new columns being added to incoming files.
3. Raises alerts and logs issues in the audit table when incoming files contain missing columns.
4. Raises alerts and logs issues when incoming files contain column data type changes.
5. Identifies potential column renaming and flags it for review.
6. Generates dynamic ingestion scripts, allowing data to be loaded into different downstream tables without hardcoding the ingestion logic for a specific table.

### Disadvantages

- Requires significant upfront effort to design and develop the framework.
- Requires additional metadata management and maintenance.

### Conclusion

Metadata-driven ingestion provides a more controlled and scalable approach to handling schema drift.

By validating the incoming file structure against a schema registry before ingestion, the framework can identify potential data quality issues and determine whether a file should be loaded, logged or rejected.

Unlike the other approaches, it introduces a layer of abstraction between the incoming source file and the downstream target table.

This makes the ingestion process more flexible and maintainable, particularly when dealing with multiple source systems and evolving file structures.

### Further Reading

For more details about the implementation and processing logic, refer to the **Metadata-driven ingestion** folder.

---

## 7. Overall Comparison

| Capability | Positional-Based | Column Name-Based | Variant-Based | Metadata-Driven |
|---|---|---|---|---|
| Handles column reordering | No | Yes | No, not automatically | Yes |
| Handles additional columns | Depends on mapping | Yes, extra columns can be ignored | Requires mapping updates | Yes, based on defined rules |
| Detects missing columns | No automatic detection | Not reliably | No automatic detection | Yes |
| Detects renamed columns | No | No | No automatic detection | Yes, potential renames can be flagged |
| Supports metadata columns | Possible with explicit mapping | Limited | Yes | Yes |
| Handles schema drift | Limited | Partial | Partial | Yes, through validation rules |
| Implementation complexity | Low | Low | Medium | High |

## 8. Final Thoughts

Each ingestion approach has its own advantages and limitations.

- **Positional-based ingestion** is straightforward but highly dependent on the consistency of source column positions.
- **Column name-based ingestion** addresses column reordering but does not fully protect against missing or renamed columns.
- **Variant-based ingestion** provides flexibility at the raw ingestion layer but still relies on explicit positional mappings.
- **Metadata-driven ingestion** introduces a validation framework that can identify schema changes before data reaches downstream tables.

The key takeaway from this project is that **successful data ingestion does not necessarily guarantee data correctness**.

A robust ingestion framework should validate incoming data structures, identify schema changes, maintain audit records and apply appropriate ingestion rules before loading data into downstream tables.
