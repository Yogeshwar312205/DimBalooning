"""
Dynamic API Key Loader

This module automatically discovers and loads all Gemini API keys from environment variables.
Supports multiple configuration patterns:
1. Numbered keys: GEMINI_API_KEY_1, GEMINI_API_KEY_2, ..., GEMINI_API_KEY_N
2. Comma-separated list: GEMINI_API_KEYS="key1,key2,key3"
3. Single key: GEMINI_API_KEY="single_key"

Priority Order:
1. First, check for numbered keys (GEMINI_API_KEY_1, GEMINI_API_KEY_2, etc.)
2. If no numbered keys found, fall back to GEMINI_API_KEYS
3. If still empty, fall back to GEMINI_API_KEY

The system dynamically adapts when new keys are added to the environment.
"""

import os
import re
from typing import List, Dict


def load_api_keys() -> List[str]:
    """
    Dynamically load all Gemini API keys from environment variables.
    
    Returns:
        List[str]: List of valid API keys (duplicates removed, empty strings filtered)
    """
    keys = []
    
    # Strategy 1: Load numbered keys (GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...)
    numbered_keys = _load_numbered_keys()
    
    if numbered_keys:
        keys = numbered_keys
        print(f"✅ [Key Loader] Loaded {len(keys)} numbered API keys (GEMINI_API_KEY_1 to GEMINI_API_KEY_{len(keys)})")
    else:
        # Strategy 2: Fall back to comma-separated GEMINI_API_KEYS
        comma_separated = _load_comma_separated_keys()
        if comma_separated:
            keys = comma_separated
            print(f"✅ [Key Loader] Loaded {len(keys)} API keys from GEMINI_API_KEYS")
        else:
            # Strategy 3: Fall back to single GEMINI_API_KEY
            single_key = _load_single_key()
            if single_key:
                keys = [single_key]
                print(f"✅ [Key Loader] Loaded 1 API key from GEMINI_API_KEY")
    
    # Validate and clean keys
    keys = _validate_keys(keys)
    
    if not keys:
        print("❌ [Key Loader] WARNING: No valid API keys found!")
        print("   Please set either:")
        print("   - GEMINI_API_KEY_1, GEMINI_API_KEY_2, ... (recommended for multiple keys)")
        print("   - GEMINI_API_KEYS='key1,key2,key3' (comma-separated)")
        print("   - GEMINI_API_KEY='single_key' (single key)")
    
    return keys


def _load_numbered_keys() -> List[str]:
    """
    Load keys from numbered environment variables (GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...).
    Automatically discovers all numbered keys up to the first gap.
    """
    keys = []
    index = 1
    max_index = 100  # Safety limit to prevent infinite loops
    
    while index <= max_index:
        key = os.getenv(f"GEMINI_API_KEY_{index}")
        if key and key.strip():
            keys.append(key.strip())
            index += 1
        else:
            # Stop at the first missing key
            break
    
    return keys


def _load_comma_separated_keys() -> List[str]:
    """Load keys from GEMINI_API_KEYS comma-separated list."""
    raw_keys = os.getenv("GEMINI_API_KEYS", "")
    if not raw_keys:
        return []
    
    keys = [k.strip() for k in raw_keys.split(",") if k.strip()]
    return keys


def _load_single_key() -> str:
    """Load single key from GEMINI_API_KEY."""
    key = os.getenv("GEMINI_API_KEY", "")
    return key.strip() if key else ""


def _validate_keys(keys: List[str]) -> List[str]:
    """
    Validate and clean the list of API keys.
    - Remove duplicates (keep first occurrence)
    - Filter out empty strings
    - Filter out keys that are too short
    """
    if not keys:
        return []
    
    # Remove duplicates while preserving order
    seen = set()
    unique_keys = []
    for key in keys:
        if key and key not in seen:
            if len(key) >= 10:  # Basic validation: key should be at least 10 chars
                seen.add(key)
                unique_keys.append(key)
            else:
                print(f"⚠️  [Key Loader] Skipping invalid key (too short): {key[:6]}...")
    
    # Report duplicates
    duplicates_count = len(keys) - len(unique_keys)
    if duplicates_count > 0:
        print(f"⚠️  [Key Loader] Removed {duplicates_count} duplicate key(s)")
    
    return unique_keys


def get_key_stats() -> Dict[str, any]:
    """
    Get statistics about loaded API keys.
    
    Returns:
        Dict with keys: total_keys, source, has_rotation_enabled
    """
    keys = load_api_keys()
    
    # Determine source
    source = "none"
    if _load_numbered_keys():
        source = "numbered (GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...)"
    elif _load_comma_separated_keys():
        source = "comma-separated (GEMINI_API_KEYS)"
    elif _load_single_key():
        source = "single (GEMINI_API_KEY)"
    
    return {
        "total_keys": len(keys),
        "source": source,
        "has_rotation_enabled": len(keys) > 1,
        "keys_preview": [f"{k[:10]}...{k[-6:]}" if len(k) > 16 else f"{k[:6]}..." for k in keys[:5]]
    }


if __name__ == "__main__":
    # Test the loader
    from dotenv import load_dotenv
    from pathlib import Path
    
    # Load .env from pdf-service directory
    env_path = Path(__file__).parent.parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded environment from: {env_path}")
    else:
        print(f"⚠️  .env file not found at: {env_path}")
    
    print("=" * 70)
    print("API KEY LOADER TEST")
    print("=" * 70)
    
    keys = load_api_keys()
    stats = get_key_stats()
    
    print(f"\n📊 Statistics:")
    print(f"   Total Keys: {stats['total_keys']}")
    print(f"   Source: {stats['source']}")
    print(f"   Rotation Enabled: {'✅ Yes' if stats['has_rotation_enabled'] else '❌ No (need 2+ keys)'}")
    
    if stats['keys_preview']:
        print(f"\n🔑 Key Preview (first 5):")
        for i, preview in enumerate(stats['keys_preview'], 1):
            print(f"   Key #{i}: {preview}")
    
    print("=" * 70)
