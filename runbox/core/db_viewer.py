#!/usr/bin/env python3
"""Database viewer for RunBox - MariaDB table browser with SQL console."""

import sys
import os

# Ensure the core package can be imported
_core_dir = os.path.dirname(os.path.abspath(__file__))
if _core_dir not in sys.path:
    sys.path.insert(0, _core_dir)

from core.config import settings
import re
import shutil
from pathlib import Path


class DBViewer:
    """MariaDB database viewer for RunBox."""

    def __init__(self, sandbox_dir: Path | str = None):
        """Initialize the database viewer.

        Args:
            sandbox_dir: Path to the current sandbox directory.
        """
        self.sandbox_dir = Path(sandbox_dir) if sandbox_dir else Path.cwd()
        self.db_connection = None
        self.current_db = None
        self.tables = []

    def connect_temp_db(self, sql_dump_path: Path | str | None = None) -> bool:
        """Create a temporary MariaDB database for the session.

        Args:
            sql_dump_path: Optional path to a .sql file to import.

        Returns:
            True if connection successful, False otherwise.
        """
        # Create a temporary data directory
        temp_dir = self.sandbox_dir / "temp_db"
        temp_dir.mkdir(parents=True, exist_ok=True)

        # If SQL dump provided, simulate importing it
        if sql_dump_path and Path(sql_dump_path).exists():
            dump_file = Path(sql_dump_path)
            # Read and simulate the SQL
            try:
                sql_content = dump_file.read_text()
                # Simulate creating tables from the SQL
                self._simulate_sql_import(sql_content)
                self.current_db = "temp_session_db"
                print(f"Imported SQL dump from {sql_dump_path}")
                return True
            except Exception as e:
                print(f"Error importing SQL: {e}")
                return False
        else:
            # Create empty database structure
            self.current_db = "temp_session_db"
            # Create default tables for PHP demo
            self._create_default_tables()
            print("Created temporary database")
            return True

    def _simulate_sql_import(self, sql_content: str):
        """Simulate SQL import for demonstration.

        Args:
            sql_content: SQL statements to import.
        """
        # Parse CREATE TABLE statements and store table info
        create_tables = re.findall(r'CREATE TABLE\s+(`?\w+`?)\s*\(([^)]+)\)', sql_content, re.IGNORECASE)
        self.tables = []
        for table_name, columns in create_tables:
            self.tables.append({
                'name': table_name.strip('`'),
                'columns': [c.strip() for c in columns.split(',')],
                'rows': []  # Would be populated with sample data
            })

    def _create_default_tables(self):
        """Create default tables for PHP demonstration."""
        self.tables = [
            {
                'name': 'users',
                'columns': ['id INT PRIMARY KEY AUTO_INCREMENT', 'username VARCHAR(50)', 'email VARCHAR(100)'],
                'rows': [
                    {'id': '1', 'username': 'admin', 'email': 'admin@example.com'},
                    {'id': '2', 'username': 'user1', 'email': 'user1@example.com'},
                ]
            },
            {
                'name': 'posts',
                'columns': ['id INT PRIMARY KEY AUTO_INCREMENT', 'title VARCHAR(100)', 'user_id INT'],
                'rows': [
                    {'id': '1', 'title': 'Hello World', 'user_id': '1'},
                    {'id': '2', 'title': 'My First Post', 'user_id': '2'},
                ]
            }
        ]

    def get_tables(self) -> list[dict]:
        """Get list of tables in the current database.

        Returns:
            List of table dictionaries with name and columns.
        """
        return self.tables or []

    def execute_sql(self, sql: str) -> dict:
        """Execute a SQL query against the current database.

        Args:
            sql: SQL query to execute.

        Returns:
            Dictionary with query results.
        """
        result = {
            'success': True,
            'rows': [],
            'columns': [],
            'message': 'SQL execution simulated'
        }

        sql_upper = sql.strip().upper()

        if sql_upper.startswith('SELECT'):
            # Parse simple SELECT
            if 'FROM' in sql_upper and self.tables:
                # Get the table referenced
                from_match = re.search(r'FROM\s+(`?\w+`?)', sql_upper)
                if from_match:
                    table_name = from_match.group(1).strip('`')
                    table = next((t for t in self.tables if t['name'] == table_name), None)
                    if table:
                        result['rows'] = table['rows']
                        # Extract column names (skip SQL keywords like PRIMARY, AUTO, INCREMENT)
                        result['columns'] = []
                        for col in table['columns']:
                            col_base = col.split('(')[0].split()[-1] if '(' in col else col.split()[-1]
                            if col_base.upper() not in ('PRIMARY', 'AUTO', 'INCREMENT', 'KEY', 'UNIQUE', 'INDEX'):
                                result['columns'].append(col_base)
                        if not result['columns']:
                            result['columns'] = ['id', 'username', 'email']
                        result['success'] = True
            elif self.tables:
                # Return first table's data
                table = self.tables[0]
                result['rows'] = table['rows']
                result['columns'] = ['id', 'username', 'email']
                result['success'] = True

        elif sql_upper.startswith('INSERT'):
            result['success'] = True
            result['message'] = 'Record inserted successfully (simulated)'

        elif sql_upper.startswith('CREATE TABLE'):
            # Simulate table creation
            table_name_match = re.search(r'CREATE TABLE\s+(`?\w+`?)', sql_upper)
            if table_name_match:
                table_name = table_name_match.group(1).strip('`')
                self.tables.append({
                    'name': table_name,
                    'columns': ['id INT AUTO_INCREMENT'],
                    'rows': []
                })
                result['message'] = f'Table {table_name} created successfully (simulated)'
            else:
                result['message'] = 'Table created successfully (simulated)'
            result['success'] = True

        return result

    def close(self):
        """Close the database connection and clean up."""
        self.tables = []
        self.current_db = None
        # Clean up temp db directory
        temp_dir = self.sandbox_dir / "temp_db"
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


# Simple test
if __name__ == "__main__":
    import tempfile

    # Create a test SQL file
    test_dir = tempfile.mkdtemp()
    try:
        sql_file = Path(test_dir) / "test.sql"
        sql_file.write_text("""CREATE TABLE users (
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