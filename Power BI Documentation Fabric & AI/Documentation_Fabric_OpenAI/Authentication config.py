# config.py
# Fabric notebooks have notebookutils pre-installed — no imports needed for it.

# ── Fabric workspace & semantic model ────────────────────────────────────────
FABRIC_CONFIG = {
    'workspace_id': '66bb8445-0266-4fc0-bea9-dcfac3acff5d',
    'dataset_id':   '10f5b475-3476-4241-9f86-85583bd59206',
}

# ── Azure Key Vault ───────────────────────────────────────────────────────────
KEY_VAULT_URL = "https://keyvaulthorea1.vault.azure.net/"

def get_kv_secret(secret_name: str) -> str:
    """Retrieve a secret from Azure Key Vault via Fabric's built-in notebookutils."""
    return notebookutils.credentials.getSecret(KEY_VAULT_URL, secret_name)

# ── AI / OpenAI configuration ─────────────────────────────────────────────────
# Before using, store your keys in Key Vault and update the secret names below.
# For Azure OpenAI: set provider to 'azure' and fill endpoint + deployment_name.
# For standard OpenAI: set provider to 'openai' — endpoint and api_version are ignored.
AI_CONFIG = {
    'provider': 'openai',
    'api_key':  get_kv_secret('OPENAI-API-KEY'),  # Key Vault secret name you created
    'deployment_name': 'gpt-4o',                  # Model to use
}
