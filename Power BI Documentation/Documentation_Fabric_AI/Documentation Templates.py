# doc_generator.py
from jinja2 import Template
import markdown2
from datetime import datetime
from typing import Dict, List, Any
import json


class DocumentationGenerator:
    def __init__(self, enhanced_metadata: Dict):
        self.metadata = enhanced_metadata
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def generate_all_outputs(self):
        """Generate all documentation outputs."""
        md_content = self.generate_markdown()
        with open('semantic_model_documentation.md', 'w', encoding='utf-8') as f:
            f.write(md_content)
        print("Generated: semantic_model_documentation.md")

        html_content = self.generate_html(md_content)
        with open('semantic_model_documentation.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
        print("Generated: semantic_model_documentation.html")

        with open('semantic_model_catalog.json', 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False)
        print("Generated: semantic_model_catalog.json")

        ref_content = self.generate_quick_reference()
        with open('quick_reference.md', 'w', encoding='utf-8') as f:
            f.write(ref_content)
        print("Generated: quick_reference.md")

    def _build_context(self) -> Dict:
        """Build template context from metadata."""
        summary = self.metadata.get('summary', {})
        stats = summary.get('statistics', {})
        complexity = summary.get('complexity_analysis', {})

        measure_count = stats.get('measure_count', 1) or 1
        simple_count = complexity.get('simple_measures', 0)
        moderate_count = complexity.get('moderate_measures', 0)
        complex_count = complexity.get('complex_measures', 0)

        return {
            'model_name': summary.get('model_name', 'Semantic Model'),
            'workspace_name': summary.get('workspace_name', ''),
            'timestamp': self.timestamp,
            'last_updated': summary.get('extraction_timestamp', self.timestamp),
            'tables': self.metadata.get('tables', []),
            'measures': self.metadata.get('measures', []),
            'relationships': self.metadata.get('relationships', []),
            'business_glossary': self.metadata.get('business_glossary', {}),
            'usage_examples': self.metadata.get('usage_examples', []),
            'table_count': stats.get('table_count', 0),
            'column_count': stats.get('column_count', 0),
            'measure_count': stats.get('measure_count', 0),
            'relationship_count': stats.get('relationship_count', 0),
            'hierarchy_count': stats.get('hierarchy_count', 0),
            'role_count': stats.get('role_count', 0),
            'simple_count': simple_count,
            'moderate_count': moderate_count,
            'complex_count': complex_count,
            'simple_pct': round(simple_count / measure_count * 100),
            'moderate_pct': round(moderate_count / measure_count * 100),
            'complex_pct': round(complex_count / measure_count * 100),
            'summary_stats': (
                f"This model contains {stats.get('table_count', 0)} tables, "
                f"{stats.get('measure_count', 0)} measures, and "
                f"{stats.get('relationship_count', 0)} relationships."
            ),
        }

    def generate_markdown(self) -> str:
        """Generate comprehensive Markdown documentation."""
        ctx = self._build_context()

        template = Template("""\
# {{ model_name }} Semantic Model Documentation

**Generated:** {{ timestamp }}
**Workspace:** {{ workspace_name }}
**Last Updated:** {{ last_updated }}

## Executive Summary

{{ summary_stats }}

## Table of Contents

1. [Overview](#overview)
2. [Tables](#tables)
3. [Measures](#measures)
4. [Relationships](#relationships)
5. [Business Glossary](#business-glossary)
6. [Usage Examples](#usage-examples)

---

## Overview

This semantic model supports the ARIEL Analytics platform for hotel operations optimization.

### Model Statistics

| Metric | Count |
|--------|-------|
| Tables | {{ table_count }} |
| Columns | {{ column_count }} |
| Measures | {{ measure_count }} |
| Relationships | {{ relationship_count }} |
| Hierarchies | {{ hierarchy_count }} |
| Security Roles | {{ role_count }} |

### Measure Complexity Distribution

- **Simple**: {{ simple_count }} ({{ simple_pct }}%)
- **Moderate**: {{ moderate_count }} ({{ moderate_pct }}%)
- **Complex**: {{ complex_count }} ({{ complex_pct }}%)

---

## Tables

{% for table in tables %}
### {{ table.name }}

**Type:** {{ table.type }}
**Row Count:** {{ table.row_count | int | string if table.row_count else "N/A" }}
**Hidden:** {{ "Yes" if table.is_hidden else "No" }}

{{ table.get('business_description', table.get('description', '')) }}

{% if table.get('purpose') %}**Purpose:** {{ table.purpose }}{% endif %}

{% if table.get('key_metrics') %}**Key Metrics:** {{ table.key_metrics }}{% endif %}

{% if table.get('data_quality_notes') %}**Data Quality Notes:** {{ table.data_quality_notes }}{% endif %}

{% if table.get('columns') %}
#### Columns

| Column | Type | Description |
|--------|------|-------------|
{% for col in table.columns %}| {{ col.column_name }} | {{ col.data_type }} | {{ col.get('business_meaning', col.get('description', '')) }} |
{% endfor %}
{% endif %}

{% endfor %}

---

## Measures

{% for measure in measures %}
### {{ measure.name }}

**Table:** {{ measure.table_name }}
**Complexity:** {{ measure.complexity }}
**Format:** {{ measure.get('format_string', '') }}
{% if measure.get('is_hidden') %}**Hidden:** Yes{% endif %}

{{ measure.get('business_description', measure.get('description', '')) }}

{% if measure.get('use_cases') %}**Use Cases:** {{ measure.use_cases }}{% endif %}

{% if measure.get('interpretation_guide') %}**How to Interpret:** {{ measure.interpretation_guide }}{% endif %}

{% if measure.get('dax_expression') %}
**DAX Expression:**
```dax
{{ measure.dax_expression }}
```
{% endif %}

{% if measure.get('dependencies') %}
**Dependencies:** {{ measure.dependencies | join(', ') }}
{% endif %}

{% endfor %}

---

## Relationships

| From Table | From Column | To Table | To Column | Cardinality | Active |
|-----------|-------------|----------|-----------|-------------|--------|
{% for rel in relationships %}| {{ rel.from_table }} | {{ rel.from_column }} | {{ rel.to_table }} | {{ rel.to_column }} | {{ rel.cardinality }} | {{ "Yes" if rel.is_active else "No" }} |
{% endfor %}

---

## Business Glossary

{% for term, info in business_glossary.items() %}
### {{ term }}

{{ info.get('definition', '') }}

{% if info.get('context') %}**In this model:** {{ info.context }}{% endif %}

{% if info.get('related_objects') %}**Related:** {{ info.related_objects | join(', ') }}{% endif %}

{% endfor %}

---

## Usage Examples

{% for example in usage_examples %}
### {{ loop.index }}. {{ example.get('scenario', '') }}

**Measures used:** {{ example.get('measures_used', []) | join(', ') }}

**Filters:** {{ example.get('filters_applied', '') }}

**Expected insights:** {{ example.get('expected_insights', '') }}

**Recommended visualisation:** {{ example.get('visualization_recommendation', '') }}

{% endfor %}
""")

        return template.render(**ctx)

    def generate_html(self, md_content: str = None) -> str:
        """Convert Markdown documentation to a styled HTML page."""
        if md_content is None:
            md_content = self.generate_markdown()

        body = markdown2.markdown(
            md_content,
            extras=["tables", "fenced-code-blocks", "header-ids"]
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Semantic Model Documentation</title>
    <style>
        body {{ font-family: Segoe UI, Arial, sans-serif; max-width: 1100px; margin: 40px auto; padding: 0 20px; color: #333; }}
        h1 {{ color: #0078d4; border-bottom: 2px solid #0078d4; padding-bottom: 8px; }}
        h2 {{ color: #106ebe; border-bottom: 1px solid #ddd; padding-bottom: 4px; margin-top: 40px; }}
        h3 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
        th {{ background: #0078d4; color: white; padding: 8px 12px; text-align: left; }}
        td {{ padding: 8px 12px; border-bottom: 1px solid #ddd; }}
        tr:hover {{ background: #f5f9ff; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; }}
        pre {{ background: #f4f4f4; padding: 16px; border-radius: 4px; overflow-x: auto; }}
        pre code {{ background: none; padding: 0; }}
        .generated {{ color: #888; font-size: 0.85em; }}
    </style>
</head>
<body>
{body}

<hr>
<h2>Diagrams</h2>

<h3>Table Relationships</h3>
<img src="semantic_model_relationships.png" alt="Table Relationships" style="max-width:100%; border:1px solid #ddd; border-radius:4px; padding:8px;">

<h3>Measure Dependencies</h3>
<img src="measure_dependencies.png" alt="Measure Dependencies" style="max-width:100%; border:1px solid #ddd; border-radius:4px; padding:8px;">

<p class="generated">Generated by ARIEL Documentation Tool on {self.timestamp}</p>
</body>
</html>"""

    def generate_quick_reference(self) -> str:
        """Generate a concise quick-reference guide for end users."""
        measures = self.metadata.get('measures', [])
        tables = self.metadata.get('tables', [])
        summary = self.metadata.get('summary', {})
        model_name = summary.get('model_name', 'Semantic Model')

        lines = [
            f"# {model_name} — Quick Reference",
            f"\n_Generated: {self.timestamp}_\n",
            "---\n",
            "## Key Measures\n",
            "| Measure | Table | Description | Complexity |",
            "|---------|-------|-------------|------------|",
        ]

        for m in sorted(measures, key=lambda x: x.get('complexity', ''), reverse=True):
            if not m.get('is_hidden', False):
                desc = m.get('business_description', m.get('description', ''))[:80]
                lines.append(
                    f"| {m['name']} | {m.get('table_name', '')} | {desc} | {m.get('complexity', '')} |"
                )

        lines += [
            "\n---\n",
            "## Tables\n",
            "| Table | Rows | Description |",
            "|-------|------|-------------|",
        ]

        for t in tables:
            if not t.get('is_hidden', False):
                desc = t.get('business_description', t.get('description', ''))[:80]
                row_count = f"{t['row_count']:,}" if t.get('row_count') else "N/A"
                lines.append(f"| {t['name']} | {row_count} | {desc} |")

        lines += [
            "\n---\n",
            "## Tips\n",
            "- Use **slicers** on date and property dimensions to filter all visuals consistently.",
            "- Prefer pre-built measures over creating ad-hoc calculated columns.",
            "- Complex measures may be slow on large date ranges — narrow filters improve performance.",
        ]

        return "\n".join(lines)
