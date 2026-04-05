# pipeline.py
import os
os.makedirs('/lakehouse/default/Files/Documentation_Output_AIFunction/', exist_ok=True)
os.chdir('/lakehouse/default/Files/Documentation_Output_AIFunction/')

# 1. Extract metadata from the semantic model
extractor = SemanticModelMetadataExtractor(
    workspace_name=FABRIC_CONFIG['workspace_id'],
    model_name=FABRIC_CONFIG['dataset_id']
)
metadata = extractor.extract_all_metadata()

# 2. Enhance with AI descriptions (uses OpenAI in parallel)
enhancer = AIDocumentationEnhancer(AI_CONFIG)
enhanced_metadata = enhancer.enhance_metadata(metadata)

# 3. Generate documentation files
doc_gen = DocumentationGenerator(enhanced_metadata)
doc_gen.generate_all_outputs()

# 4. Generate relationship diagrams
visualizer = ModelVisualizer(enhanced_metadata)
visualizer.generate_relationship_diagram()
visualizer.generate_measure_dependency_graph()

print("Done! Check your lakehouse Files for the output.")
