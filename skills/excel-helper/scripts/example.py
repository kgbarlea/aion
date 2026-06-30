#!/usr/bin/env python3
"""
Excel Helper Script - Create Excel files from CSV data

This script demonstrates how to create Excel files from CSV data using pandas and openpyxl.
"""

import pandas as pd
from io import StringIO
import sys
import os

def create_excel_from_csv(csv_data, output_filename, sheet_name='Sheet1'):
    """
    Create an Excel file from CSV data.
    
    Args:
        csv_data (str): CSV formatted data as a string
        output_filename (str): Name of the output Excel file
        sheet_name (str): Name of the worksheet (default: 'Sheet1')
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Read CSV data into a DataFrame
        df = pd.read_csv(StringIO(csv_data))
        
        # Write to Excel file
        df.to_excel(output_filename, index=False, engine='openpyxl', sheet_name=sheet_name)
        
        print(f"Excel file created: {output_filename}")
        print(f"Data shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        
        return True
        
    except Exception as e:
        print(f"Error creating Excel file: {e}")
        return False

def main():
    # Example usage with sample data
    sample_csv = """Order ID,Product Name,Category,Quantity,Price,Customer Name,Order Date
1001,Laptop,Electronics,2,1200.00,John Smith,2026-01-15
1002,Mouse,Electronics,5,25.00,Jane Doe,2026-01-16
1003,Desk Chair,Furniture,3,150.00,Bob Johnson,2026-01-17
1004,Notebook,Office Supplies,10,5.00,Alice Brown,2026-01-18
1005,Water Bottle,Sports,8,12.00,Charlie Wilson,2026-01-19"""
    
    output_file = "sample_orders.xlsx"
    
    print("Creating Excel file from CSV data...")
    success = create_excel_from_csv(sample_csv, output_file)
    
    if success:
        print("\nFirst few rows of the data:")
        df = pd.read_csv(StringIO(sample_csv))
        print(df.head())
    else:
        print("Failed to create Excel file.")
        sys.exit(1)

if __name__ == "__main__":
    main()
