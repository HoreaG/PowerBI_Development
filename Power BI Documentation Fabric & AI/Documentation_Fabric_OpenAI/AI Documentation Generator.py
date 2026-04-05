# ai_enhancer.py
from openai import AzureOpenAI, OpenAI
from typing import Dict, List, Any
import json
import time
from tenacity import retry, stop_after_attempt, wait_exponential


class AIDocumentationEnhancer:
    def __init__(self, ai_config: Dict):
        self.ai_config = ai_config
        self.client = self._setup_ai_client()

    def _setup_ai_client(self):
        """Setup AI client based on provider."""
        if self.ai_config['provider'] == 'azure':
            return AzureOpenAI(
                azure_endpoint=self.ai_config['endpoint'],
                api_key=self.ai_config['api_key'],
                api_version=self.ai_config['api_version']
            )
        else:
            return OpenAI(api_key=self.ai_config['api_key'])

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def _call_ai(self, prompt: str, system_prompt: str = None) -> str:
        """Call AI API with retry logic."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.ai_config['deployment_name'],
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
            metadata['tables'],
            metadata['columns'],
            system_prompt
        )

        print("Enhancing measure descriptions...")
        enhanced_metadata['measures'] = self._enhance_measures(
            metadata['measures'],
            system_prompt
        )

        print("Generating business glossary...")
        enhanced_metadata['business_glossary'] = self._generate_business_glossary(
            metadata,
            system_prompt
        )

        print("Generating usage examples...")
        enhanced_metadata['usage_examples'] = self._generate_usage_examples(
            metadata,
            system_prompt
        )

        return enhanced_metadata

    def _enhance_tables(self, tables: List[Dict], columns: List[Dict],
                        system_prompt: str) -> List[Dict]:
        """Enhance table descriptions with AI."""
        enhanced_tables = []

        for table in tables:
            table_columns = [col for col in columns if col['table_name'] == table['name']]
            column_names = [col['column_name'] for col in table_columns]

            prompt = f"""
            Analyze this PowerBI table and provide comprehensive documentation:

            Table Name: {table['name']}
            Table Type: {table.get('type', 'Unknown')}
            Columns: {', '.join(column_names[:20])}
            Row Count: {table.get('row_count', 'Unknown')}

            Provide a JSON response with:
            1. business_description: Clear explanation of what this table represents in the hotel context
            2. purpose: The business purpose and primary use cases
            3. key_metrics: Important metrics or KPIs derived from this table
            4. data_quality_notes: Any important considerations for data quality
            5. common_filters: Typical filters users might apply
            6. related_tables: Tables commonly joined with this one

            Format as valid JSON.
            """

            try:
                response = self._call_ai(prompt, system_prompt)
                ai_enhancements = self._parse_json(response)
                enhanced_table = {**table, **ai_enhancements}
                enhanced_table['columns'] = self._enhance_columns(
                    table_columns, table['name'], system_prompt
                )
                enhanced_tables.append(enhanced_table)
                time.sleep(0.5)
            except Exception as e:
                print(f"Error enhancing table {table['name']}: {str(e)}")
                enhanced_table = table.copy()
                enhanced_table['ai_enhancement_error'] = str(e)
                enhanced_tables.append(enhanced_table)

        return enhanced_tables

    def _enhance_columns(self, columns: List[Dict], table_name: str,
                         system_prompt: str) -> List[Dict]:
        """Enhance column descriptions in batches of 10."""
        enhanced_columns = []
        batch_size = 10

        for i in range(0, len(columns), batch_size):
            batch = columns[i:i + batch_size]
            column_info = [f"{col['column_name']} ({col['data_type']})" for col in batch]

            prompt = f"""
            For the table "{table_name}" in a hotel analytics system, provide business descriptions
            for these columns:

            {json.dumps(column_info, indent=2)}

            Return a JSON object where each key is the column name and the value is an object with:
            - business_meaning: What this column represents in business terms
            - typical_values: Example values or ranges
            - usage_notes: When and how to use this column

            Keep descriptions concise but informative.
            """

            try:
                response = self._call_ai(prompt, system_prompt)
                column_descriptions = self._parse_json(response)
                for col in batch:
                    col_name = col['column_name']
                    if col_name in column_descriptions:
                        enhanced_columns.append({**col, **column_descriptions[col_name]})
                    else:
                        enhanced_columns.append(col.copy())
            except Exception as e:
                print(f"Error enhancing columns batch for {table_name}: {str(e)}")
                enhanced_columns.extend(batch)

        return enhanced_columns

    def _enhance_measures(self, measures: List[Dict], system_prompt: str) -> List[Dict]:
        """Enhance measure descriptions with AI analysis."""
        enhanced_measures = []

        for measure in measures:
            prompt = f"""
            Analyze this PowerBI measure for a hotel analytics system:

            Measure Name: {measure['name']}
            Table: {measure.get('table_name', 'Model')}
            DAX Expression: {measure.get('dax_expression', 'Not available')[:500]}
            Complexity: {measure.get('complexity', 'Unknown')}
            Dependencies: {', '.join(measure.get('dependencies', [])[:5])}

            Provide a JSON response with:
            1. business_description: Plain English explanation of what this calculates
            2. use_cases: Specific business scenarios where this measure is valuable
            3. interpretation_guide: How to interpret the results
            4. common_mistakes: Common misinterpretations or usage errors
            5. performance_notes: Any performance considerations
            6. related_measures: Other measures often used together

            Format as valid JSON.
            """

            try:
                response = self._call_ai(prompt, system_prompt)
                ai_enhancements = self._parse_json(response)
                enhanced_measures.append({**measure, **ai_enhancements})
                time.sleep(0.5)
            except Exception as e:
                print(f"Error enhancing measure {measure['name']}: {str(e)}")
                enhanced_measure = measure.copy()
                enhanced_measure['ai_enhancement_error'] = str(e)
                enhanced_measures.append(enhanced_measure)

        return enhanced_measures

    def _generate_business_glossary(self, metadata: Dict, system_prompt: str) -> Dict:
        """Generate a business glossary from the model."""
        prompt = f"""
        Based on this PowerBI semantic model for hotel analytics with:
        - {len(metadata['tables'])} tables
        - {len(metadata['measures'])} measures
        - Table names: {', '.join([t['name'] for t in metadata['tables'][:10]])}
        - Key measures: {', '.join([m['name'] for m in metadata['measures'][:10]])}

        Generate a business glossary with 15-20 key terms that users need to understand.
        Include both general hotel industry terms and specific terms from this model.

        Format as JSON with structure:
        {{
            "term": {{
                "definition": "Clear business definition",
                "context": "How it's used in this model",
                "related_objects": ["list of related tables/measures"]
            }}
        }}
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

        Available key measures: {', '.join([m['name'] for m in metadata['measures'][:15]])}
        Available tables: {', '.join([t['name'] for t in metadata['tables'][:10]])}

        For each example, provide:
        1. scenario: Business question being answered
        2. measures_used: List of measures involved
        3. filters_applied: Common filters for this scenario
        4. expected_insights: What users should look for
        5. visualization_recommendation: Best chart type for this analysis

        Format as JSON array.
        """

        try:
            response = self._call_ai(prompt, system_prompt)
            return self._parse_json(response)
        except Exception as e:
            print(f"Error generating usage examples: {str(e)}")
            return []
