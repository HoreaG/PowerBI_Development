# ai_enhancer.py
# Uses standard OpenAI with parallel processing for faster execution.
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed
from tenacity import retry, stop_after_attempt, wait_exponential
from typing import Dict, List, Any
import json


class AIDocumentationEnhancer:
    def __init__(self, ai_config: Dict):
        self.model = ai_config.get('deployment_name', 'gpt-4o')
        self.client = OpenAI(api_key=ai_config['api_key'])

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def _call_ai(self, prompt: str, system_prompt: str = None) -> str:
        """Call OpenAI API with retry logic."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.3,
            max_tokens=1000
        )
        return response.choices[0].message.content

    def _parse_json(self, response: str):
        """Parse JSON from AI response, handling empty responses and markdown code fences."""
        if not response or not response.strip():
            return {}
        response = response.strip()
        # Strip markdown code fences
        if response.startswith('```'):
            lines = response.split('\n')
            response = '\n'.join(lines[1:-1]).strip()
        # If still not JSON, try to extract JSON block from within the text
        if not response.startswith(('{', '[')):
            import re
            match = re.search(r'(\{.*\}|\[.*\])', response, re.DOTALL)
            if match:
                response = match.group(1)
        return json.loads(response)

    def enhance_metadata(self, metadata: Dict) -> Dict:
        """Enhance all metadata with AI-generated descriptions."""
        enhanced_metadata = metadata.copy()

        system_prompt = """You are a data documentation expert specializing in hotel analytics
        and business intelligence. You're documenting a PowerBI semantic model for the ARIEL
        Analytics platform. Provide clear, business-focused descriptions that help users
        understand the purpose and usage of each component."""

        print("Enhancing table descriptions...")
        enhanced_metadata['tables'] = self._enhance_tables(
            metadata['tables'], metadata['columns'], system_prompt
        )

        print("Enhancing measure descriptions...")
        enhanced_metadata['measures'] = self._enhance_measures(
            metadata['measures'], system_prompt
        )

        print("Generating business glossary...")
        enhanced_metadata['business_glossary'] = self._generate_business_glossary(
            metadata, system_prompt
        )

        print("Generating usage examples...")
        enhanced_metadata['usage_examples'] = self._generate_usage_examples(
            metadata, system_prompt
        )

        return enhanced_metadata

    def _enhance_tables(self, tables: List[Dict], columns: List[Dict],
                        system_prompt: str) -> List[Dict]:
        """Enhance all tables in parallel."""
        column_map = {}
        for col in columns:
            column_map.setdefault(col['table_name'], []).append(col)

        def process_table(table):
            table_cols = column_map.get(table['name'], [])
            column_names = ', '.join([c['column_name'] for c in table_cols[:20]])
            prompt = f"""
            Analyze this PowerBI table and provide comprehensive documentation:
            Table Name: {table['name']}
            Table Type: {table.get('type', 'Unknown')}
            Columns: {column_names}
            Row Count: {table.get('row_count', 'Unknown')}

            Return ONLY a valid JSON object (no markdown) with:
            business_description, purpose, key_metrics, data_quality_notes,
            common_filters, related_tables
            """
            try:
                response = self._call_ai(prompt, system_prompt)
                ai_data = self._parse_json(response)
                enhanced = {**table, **ai_data}
            except Exception as e:
                print(f"Error enhancing table {table['name']}: {str(e)}")
                enhanced = table.copy()

            enhanced['columns'] = self._enhance_columns(table_cols, table['name'], system_prompt)
            return enhanced

        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(process_table, tables))

        return results

    def _enhance_columns(self, columns: List[Dict], table_name: str,
                         system_prompt: str) -> List[Dict]:
        """Enhance all columns for a table in parallel."""
        if not columns:
            return columns

        def process_column(col):
            prompt = f"""
            For the table "{table_name}" in a hotel analytics system, document this column:
            Column: {col['column_name']} ({col.get('data_type', '')})

            Return ONLY a valid JSON object (no markdown) with:
            business_meaning, typical_values, usage_notes
            """
            try:
                response = self._call_ai(prompt, system_prompt)
                ai_data = self._parse_json(response)
                return {**col, **ai_data}
            except Exception:
                return col.copy()

        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(process_column, columns))

        return results

    def _enhance_measures(self, measures: List[Dict], system_prompt: str) -> List[Dict]:
        """Enhance all measures in parallel."""
        def process_measure(measure):
            prompt = f"""
            Analyze this PowerBI measure for a hotel analytics system:
            Measure Name: {measure['name']}
            Table: {measure.get('table_name', 'Model')}
            DAX Expression: {measure.get('dax_expression', 'Not available')[:500]}
            Complexity: {measure.get('complexity', 'Unknown')}
            Dependencies: {', '.join(measure.get('dependencies', [])[:5])}

            Return ONLY a valid JSON object (no markdown) with:
            business_description, use_cases, interpretation_guide,
            common_mistakes, performance_notes, related_measures
            """
            try:
                response = self._call_ai(prompt, system_prompt)
                ai_data = self._parse_json(response)
                return {**measure, **ai_data}
            except Exception as e:
                print(f"Error enhancing measure {measure['name']}: {str(e)}")
                enhanced = measure.copy()
                enhanced['ai_enhancement_error'] = str(e)
                return enhanced

        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(process_measure, measures))

        return results

    def _generate_business_glossary(self, metadata: Dict, system_prompt: str) -> Dict:
        """Generate a business glossary from the model."""
        prompt = f"""
        Based on this PowerBI semantic model for hotel analytics:
        - {len(metadata['tables'])} tables: {', '.join([t['name'] for t in metadata['tables'][:10]])}
        - {len(metadata['measures'])} measures: {', '.join([m['name'] for m in metadata['measures'][:10]])}

        Generate a business glossary with 15-20 key terms.
        Return ONLY a valid JSON object (no markdown) where each key is a term and the value has:
        definition, context, related_objects (array)
        """
        try:
            response = self._call_ai(prompt, system_prompt)
            return self._parse_json(response)
        except Exception as e:
            print(f"Error generating business glossary: {str(e)}")
            return {}

    def _generate_usage_examples(self, metadata: Dict, system_prompt: str) -> List[Dict]:
        """Generate practical usage examples."""
        prompt = f"""
        Create 5 practical usage examples for this hotel analytics semantic model.
        Available measures: {', '.join([m['name'] for m in metadata['measures'][:15]])}
        Available tables: {', '.join([t['name'] for t in metadata['tables'][:10]])}

        Return ONLY a valid JSON array (no markdown) where each item has:
        scenario, measures_used (array), filters_applied,
        expected_insights, visualization_recommendation
        """
        try:
            response = self._call_ai(prompt, system_prompt)
            return self._parse_json(response)
        except Exception as e:
            print(f"Error generating usage examples: {str(e)}")
            return []
