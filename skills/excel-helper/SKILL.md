---
name: excel-helper
description: Create and manipulate Excel files from CSV data or other sources. Use when you need to convert data to Excel format, work with spreadsheets, or generate reports.
---

# Excel Helper

## Overview

This skill enables the agent to create, read, and manipulate Excel files (.xlsx) using pandas and openpyxl. It can convert CSV data to Excel format, create spreadsheets from scratch, and perform basic Excel operations.

## Structuring This Skill

This skill follows a **Task-Based** structure, organizing functionality around specific Excel operations that users might need to perform.

## Working with Excel Files

The Excel Helper skill provides tools and guidance for common Excel file operations:

### Creating Excel Files from CSV Data

To convert CSV data to Excel format:
1. Prepare your CSV data as a string or read it from a file
2. Use pandas to read the CSV data into a DataFrame
3. Use the DataFrame's `to_excel()` method to save as .xlsx format
4. Specify the engine as 'openpyxl' for .xlsx files

### Reading Excel Files

To read data from Excel files:
1. Use pandas `read_excel()` function to load data into a DataFrame
2. Specify the sheet name if needed (defaults to first sheet)
3. Process the DataFrame as needed for your task

### Basic Excel Operations

Common operations you can perform:
- Creating new worksheets within a workbook
- Applying basic formatting (though advanced formatting requires openpyxl directly)
- Adding charts and visualizations
- Filtering and sorting data
- Adding formulas to cells

## Scripts

The `scripts/` directory contains helper scripts for Excel operations:

### scripts/example.py

A placeholder script demonstrating the basic structure for Excel operations. Replace this with your actual implementation.

## When to Use This Skill

Use this skill when you need to:
- Convert CSV data to Excel format for reporting or sharing
- Generate Excel reports from processed data
- Read data from Excel files for further analysis
- Create simple Excel spreadsheets programmatically
- Work with tabular data that benefits from Excel's features

The skill assumes you have pandas and openpyxl installed, which are already available in the aion environment.

## Resources (optional)

Create only the resource directories this skill actually needs. Delete this section if no resources are required.

### scripts/
Executable code (Python/Bash/etc.) that can be run directly to perform specific operations.

**Examples from other skills:**
- PDF skill: `fill_fillable_fields.py`, `extract_form_field_info.py` - utilities for PDF manipulation
- DOCX skill: `document.py`, `utilities.py` - Python modules for document processing

**Appropriate for:** Python scripts, shell scripts, or any executable code that performs automation, data processing, or specific operations.

**Note:** Scripts may be executed without loading into context, but can still be read by Codex for patching or environment adjustments.

### references/
Documentation and reference material intended to be loaded into context to inform Codex's process and thinking.

**Examples from other skills:**
- Product management: `communication.md`, `context_building.md` - detailed workflow guides
- BigQuery: API reference documentation and query examples
- Finance: Schema documentation, company policies

**Appropriate for:** In-depth documentation, API references, database schemas, comprehensive guides, or any detailed information that Codex should reference while working.

### assets/
Files not intended to be loaded into context, but rather used within the output Codex produces.

**Examples from other skills:**
- Brand styling: PowerPoint template files (.pptx), logo files
- Frontend builder: HTML/React boilerplate project directories
- Typography: Font files (.ttf, .woff2)

**Appropriate for:** Templates, boilerplate code, document templates, images, icons, fonts, or any files meant to be copied or used in the final output.

---

**Not every skill requires all three types of resources.**
