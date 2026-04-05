# publisher.py
# Publishes the generated HTML documentation to an Azure Static Website.
# Prerequisites:
#   1. Azure Storage Account with Static Website enabled (index document = index.html)
#   2. Storage Account connection string stored in Key Vault as 'STORAGE-CONNECTION-STRING'
#   3. Run: %pip install azure-storage-blob

from azure.storage.blob import BlobServiceClient, ContentSettings

# ── Config ────────────────────────────────────────────────────────────────────
OUTPUT_FOLDER = '/lakehouse/default/Files/Documentation_Output_AIFunction/'
KEY_VAULT_URL = 'https://keyvaulthorea1.vault.azure.net/'

# ── Publish ───────────────────────────────────────────────────────────────────
storage_connection_string = notebookutils.credentials.getSecret(
    KEY_VAULT_URL, 'STORAGE-CONNECTION-STRING'
)

blob_service = BlobServiceClient.from_connection_string(storage_connection_string)
container = blob_service.get_container_client('$web')

files_to_publish = {
    'semantic_model_documentation.html': ('index.html', 'text/html'),
    'quick_reference.md':                ('quick_reference.md', 'text/markdown'),
    'semantic_model_relationships.png':  ('semantic_model_relationships.png', 'image/png'),
    'measure_dependencies.png':          ('measure_dependencies.png', 'image/png'),
}

for local_name, (blob_name, content_type) in files_to_publish.items():
    local_path = OUTPUT_FOLDER + local_name
    try:
        with open(local_path, 'rb') as f:
            container.upload_blob(
                blob_name, f,
                overwrite=True,
                content_settings=ContentSettings(content_type=content_type)
            )
        print(f"Published: {blob_name}")
    except Exception as e:
        print(f"Failed to publish {local_name}: {str(e)}")

print("\nDone! Your documentation is live at your Azure Static Website URL.")
