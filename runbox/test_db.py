#!/usr/bin/env python3
"""Test script for database viewer."""
import sys
import os

# Add the runbox directory to the path
sys.path.insert(0, os.path.dirname(__file__) + "/core")

from db_viewer import DBViewer
import tempfile
import shutil

# Create a test SQL file
test_dir = tempfile.mkdtemp()
try:
    sql_file = os.path.join(test_dir, "test.sql")
    with open(sql_file, "w") as f:
        f.write("""CREATE TABLE users (
            id INT PRIMARY KEY AUTO_INCREMENT,
            username VARCHAR(50),
            email VARCHAR(100)
        );

        INSERT INTO users (username, email) VALUES ('admin', 'admin@example.com');
        INSERT INTO users (username, email) VALUES ('user1', 'user1@example.com');
        """)

    # Test the DB viewer
    viewer = DBViewer()
    viewer.connect_temp_db(sql_file)

    print(f"Tables: {len(viewer.get_tables())}")
    for table in viewer.get_tables():
        print(f"  Table: {table['name']}")
        print(f"  Columns: {table['columns']}")
        print(f"  Rows: {len(table['rows'])}")

    # Test SQL execution
    result = viewer.execute_sql("SELECT * FROM users")
    print(f"\nSELECT result: success={result['success']}, columns={result['columns']}, rows={len(result['rows'])}")

    result2 = viewer.execute_sql("INSERT INTO users (username, email) VALUES ('test', 'test@example.com')")
    print(f"INSERT result: success={result2['success']}, message={result2['message']}")

    # Test CREATE TABLE
    result3 = viewer.execute_sql("CREATE TABLE posts (id INT, title VARCHAR(100))")
    print(f"CREATE TABLE result: success={result3['success']}, message={result3['message']}")
    print(f"Tables after CREATE: {len(viewer.get_tables())}")

finally:
    viewer.close()
    shutil.rmtree(test_dir, ignore_errors=True)
    print("\nDatabase viewer test completed")