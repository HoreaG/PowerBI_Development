# metadata_extractor.py
import sempy.fabric as fabric
import pandas as pd
from typing import Dict, List, Any
import json
import re
from datetime import datetime


class SemanticModelMetadataExtractor:
    def __init__(self, workspace_name: str, model_name: str):
        self.workspace_name = workspace_name
        self.model_name = model_name
        self.metadata = {}

    def extract_all_metadata(self) -> Dict[str, Any]:
        """Extract complete metadata from the semantic model."""
        print(f"Extracting metadata from {self.model_name}...")

        try:
            self.metadata['tables'] = self._extract_tables()
            self.metadata['columns'] = self._extract_columns()
            self.metadata['measures'] = self._extract_measures()
            self.metadata['relationships'] = self._extract_relationships()
            self.metadata['hierarchies'] = self._extract_hierarchies()
            self.metadata['roles'] = self._extract_roles()
            self.metadata['calculation_groups'] = self._extract_calculation_groups()
            self.metadata['summary'] = self._generate_summary()
            return self.metadata
        except Exception as e:
            print(f"Error extracting metadata: {str(e)}")
            raise

    def _extract_tables(self) -> List[Dict]:
        """Extract table information."""
        df = fabric.list_tables(
            dataset=self.model_name,
            workspace=self.workspace_name
        )
        enhanced_tables = []
        for _, row in df.iterrows():
            enhanced_tables.append({
                'name': row['Name'],
                'type': row.get('Type', 'Unknown'),
                'is_hidden': bool(row.get('Hidden', False)),
                'description': row.get('Description', ''),
                'source_type': row.get('Storage Mode', 'Import'),
                'row_count': self._get_row_count(row['Name'])
            })
        return enhanced_tables

    def _extract_columns(self) -> List[Dict]:
        """Extract column information."""
        df = fabric.list_columns(
            dataset=self.model_name,
            workspace=self.workspace_name
        )
        enhanced_columns = []
        for _, row in df.iterrows():
            enhanced_columns.append({
                'table_name': row['Table Name'],
                'column_name': row['Column Name'],
                'data_type': row.get('Data Type', ''),
                'is_hidden': bool(row.get('Hidden', False)),
                'is_key': bool(row.get('Key', False)),
                'is_nullable': bool(row.get('Is Nullable', True)),
                'format_string': row.get('Format String', ''),
                'description': row.get('Description', ''),
                'sort_by_column': row.get('Sort By Column', ''),
                'data_category': row.get('Data Category', ''),
                'summarize_by': row.get('Summarize By', 'Default')
            })
        return enhanced_columns

    def _extract_measures(self) -> List[Dict]:
        """Extract measures with DAX expressions."""
        df = fabric.list_measures(
            dataset=self.model_name,
            workspace=self.workspace_name
        )
        enhanced_measures = []
        for _, row in df.iterrows():
            raw_dax = row.get('Measure Expression', '')
            dax_expression = str(raw_dax) if pd.notna(raw_dax) else ''
            enhanced_measures.append({
                'name': row['Measure Name'],
                'table_name': row.get('Table Name', ''),
                'description': row.get('Measure Description', ''),
                'format_string': row.get('Measure Format String', ''),
                'is_hidden': bool(row.get('Hidden', False)),
                'dax_expression': dax_expression,
                'display_folder': row.get('Display Folder', ''),
                'kpi': row.get('KPI', None),
                'complexity': self._analyze_dax_complexity(dax_expression),
                'dependencies': self._extract_measure_dependencies(dax_expression)
            })
        return enhanced_measures

    def _extract_relationships(self) -> List[Dict]:
        """Extract relationship information."""
        df = fabric.list_relationships(
            dataset=self.model_name,
            workspace=self.workspace_name
        )
        enhanced_relationships = []
        for _, row in df.iterrows():
            from_table = row.get('From Table', '')
            to_table = row.get('To Table', '')
            enhanced_relationships.append({
                'name': row.get('Name', f"{from_table}_to_{to_table}"),
                'from_table': from_table,
                'from_column': row.get('From Column', ''),
                'to_table': to_table,
                'to_column': row.get('To Column', ''),
                'cardinality': row.get('Cardinality', 'ManyToOne'),
                'cross_filter_direction': row.get('Cross Filtering Behavior', 'SingleDirection'),
                'is_active': bool(row.get('Is Active', True)),
                'security_filtering_behavior': row.get('Security Filtering Behavior', 'None')
            })
        return enhanced_relationships

    def _extract_hierarchies(self) -> List[Dict]:
        """Extract hierarchy information."""
        try:
            df = fabric.list_hierarchies(
                dataset=self.model_name,
                workspace=self.workspace_name
            )
            hierarchies = []
            for _, row in df.iterrows():
                hierarchies.append({
                    'table_name': row.get('Table Name', ''),
                    'hierarchy_name': row.get('Hierarchy Name', ''),
                    'level_name': row.get('Level Name', ''),
                    'level_column': row.get('Level Column Name', ''),
                    'level_ordinal': row.get('Level Ordinal', 0),
                    'is_hidden': bool(row.get('Hidden', False))
                })
            return hierarchies
        except Exception as e:
            print(f"Warning: Could not extract hierarchies: {str(e)}")
            return []

    def _extract_roles(self) -> List[Dict]:
        """Extract security roles and RLS definitions."""
        try:
            df = fabric.list_roles(
                dataset=self.model_name,
                workspace=self.workspace_name
            )
            roles = []
            for _, row in df.iterrows():
                roles.append({
                    'role': row.get('Role', ''),
                    'table': row.get('Table', ''),
                    'filter_expression': row.get('Filter Expression', '')
                })
            return roles
        except Exception as e:
            print(f"Warning: Could not extract roles: {str(e)}")
            return []

    def _extract_calculation_groups(self) -> List[Dict]:
        """Extract calculation groups if present."""
        try:
            df = fabric.list_calculation_groups(
                dataset=self.model_name,
                workspace=self.workspace_name
            )
            return [row.to_dict() for _, row in df.iterrows()]
        except Exception as e:
            print(f"Warning: Could not extract calculation groups: {str(e)}")
            return []

    def _get_row_count(self, table_name: str) -> int:
        """Get approximate row count for a table."""
        try:
            safe_name = table_name.replace("'", "''")
            result = fabric.evaluate_dax(
                dataset=self.model_name,
                workspace=self.workspace_name,
                dax_string=f"EVALUATE ROW(\"Count\", COUNTROWS('{safe_name}'))"
            )
            return int(result.iloc[0, 0]) if not result.empty else 0
        except Exception:
            return 0

    def _analyze_dax_complexity(self, dax_expression: str) -> str:
        """Analyze DAX expression complexity."""
        if not dax_expression:
            return "Unknown"
        complex_functions = [
            'CALCULATE', 'CALCULATETABLE', 'FILTER', 'ALL', 'ALLEXCEPT',
            'EARLIER', 'RANKX', 'TOPN', 'GENERATE', 'SUMMARIZE'
        ]
        score = sum(dax_expression.upper().count(f) for f in complex_functions)
        if score == 0:
            return "Simple"
        elif score <= 3:
            return "Moderate"
        else:
            return "Complex"

    def _extract_measure_dependencies(self, dax_expression: str) -> List[str]:
        """Extract measure dependencies from DAX expression."""
        if not dax_expression:
            return []
        matches = re.findall(r'\[([^\]]+)\]', dax_expression)
        return list(set(m for m in matches if '(' not in m and ')' not in m))

    def _generate_summary(self) -> Dict[str, Any]:
        """Generate metadata summary statistics."""
        measures = self.metadata.get('measures', [])
        return {
            'extraction_timestamp': datetime.now().isoformat(),
            'workspace_name': self.workspace_name,
            'model_name': self.model_name,
            'statistics': {
                'table_count': len(self.metadata.get('tables', [])),
                'column_count': len(self.metadata.get('columns', [])),
                'measure_count': len(measures),
                'relationship_count': len(self.metadata.get('relationships', [])),
                'hierarchy_count': len(self.metadata.get('hierarchies', [])),
                'role_count': len(self.metadata.get('roles', [])),
                'calculation_group_count': len(self.metadata.get('calculation_groups', []))
            },
            'complexity_analysis': {
                'simple_measures':   len([m for m in measures if m.get('complexity') == 'Simple']),
                'moderate_measures': len([m for m in measures if m.get('complexity') == 'Moderate']),
                'complex_measures':  len([m for m in measures if m.get('complexity') == 'Complex'])
            }
        }

    def save_metadata(self, output_path: str = 'semantic_model_metadata.json'):
        """Save extracted metadata to JSON file."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False)
        print(f"Metadata saved to {output_path}")
