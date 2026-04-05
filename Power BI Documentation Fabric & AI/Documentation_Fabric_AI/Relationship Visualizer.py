# visualizer.py
# Run this in Fabric before using: %pip install graphviz
import graphviz
from typing import Dict


class ModelVisualizer:
    def __init__(self, metadata: Dict):
        self.metadata = metadata

    def generate_relationship_diagram(self, output_format: str = 'png'):
        """Generate a visual diagram of table relationships."""
        dot = graphviz.Digraph(comment='Semantic Model Relationships')
        dot.attr(rankdir='LR', size='12,8')
        dot.attr('node', shape='box', style='rounded,filled', fillcolor='lightblue')

        for table in self.metadata['tables']:
            if not table.get('is_hidden', False):
                label = f"{table['name']}\n({table['type']})"
                dot.node(table['name'], label)

        for rel in self.metadata['relationships']:
            if rel['is_active']:
                label = f"{rel['from_column']} → {rel['to_column']}\n{rel['cardinality']}"
                style = 'solid' if rel['cross_filter_direction'] == 'Both' else 'dashed'
                dot.edge(rel['from_table'], rel['to_table'], label=label, style=style)

        output_path = 'semantic_model_relationships'
        dot.render(output_path, format=output_format, cleanup=True)
        print(f"Relationship diagram saved to {output_path}.{output_format}")
        return dot

    def generate_measure_dependency_graph(self, output_format: str = 'png'):
        """Generate a dependency graph for measures."""
        dot = graphviz.Digraph(comment='Measure Dependencies')
        dot.attr(rankdir='TB', size='12,8')
        dot.attr('node', shape='ellipse', style='filled', fillcolor='lightgreen')

        measure_names = {m['name'] for m in self.metadata['measures']}

        complexity_colors = {
            'Simple':   'lightgreen',
            'Moderate': 'yellow',
            'Complex':  'orange'
        }

        for measure in self.metadata['measures']:
            if not measure.get('is_hidden', False):
                color = complexity_colors.get(measure.get('complexity', 'Simple'), 'lightgreen')
                dot.node(measure['name'], label=measure['name'], fillcolor=color)

        for measure in self.metadata['measures']:
            for dep in measure.get('dependencies', []):
                if dep in measure_names:
                    dot.edge(dep, measure['name'])

        output_path = 'measure_dependencies'
        dot.render(output_path, format=output_format, cleanup=True)
        print(f"Measure dependency graph saved to {output_path}.{output_format}")
        return dot
