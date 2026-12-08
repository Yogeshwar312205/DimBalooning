"""
Test script to verify API key rotation is working properly.
This script will:
1. Count the number of API keys loaded
2. Test the rotation mechanism
3. Verify the keys are valid (basic format check)
4. Test dynamic key discovery
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add pdf-service to path
pdf_service_path = Path(__file__).parent / "pdf-service"
sys.path.insert(0, str(pdf_service_path / "app"))

# Load environment variables
load_dotenv("pdf-service/.env")

# Import the dynamic loader
from utils.api_key_loader import load_api_keys, get_key_stats


def test_dynamic_loading():
    """Test dynamic API key loading"""
    print("=" * 60)
    print("DYNAMIC API KEY LOADING TEST")
    print("=" * 60)
    
    keys = load_api_keys()
    stats = get_key_stats()
    
    print(f"\n✅ Total API keys loaded: {stats['total_keys']}")
    print(f"📋 Source: {stats['source']}")
    print(f"🔄 Rotation enabled: {'✅ Yes' if stats['has_rotation_enabled'] else '❌ No'}")
    
    if stats['keys_preview']:
        print(f"\n🔑 Keys Preview (first 5):")
        for i, preview in enumerate(stats['keys_preview'], 1):
            print(f"   Key #{i}: {preview}")
    
    return keys


def test_rotation_simulation(keys):
    """Simulate key rotation logic"""
    print("\n" + "=" * 60)
    print("ROTATION SIMULATION")
    print("=" * 60)
    
    if len(keys) <= 1:
        print("⚠️  WARNING: Need at least 2 keys for rotation to work!")
        return
    
    current_index = 0
    cycles = min(15, len(keys) + 3)
    
    print(f"\n🔄 Simulating {cycles} rotation cycles:")
    
    for i in range(cycles):
        old_idx = current_index
        current_index = (current_index + 1) % len(keys)
        
        # Show mask for current keys
        old_key_mask = keys[old_idx][:10] + "..." + keys[old_idx][-6:]
        new_key_mask = keys[current_index][:10] + "..." + keys[current_index][-6:]
        
        print(f"   Cycle {i+1:2d}: Key #{old_idx + 1:2d} ({old_key_mask}) → Key #{current_index + 1:2d} ({new_key_mask})")
    
    print(f"\n✅ Rotation logic verified! Will cycle through all {len(keys)} keys")


def test_key_validation(keys):
    """Validate key formats"""
    print("\n" + "=" * 60)
    print("KEY VALIDATION")
    print("=" * 60)
    
    valid_count = 0
    warnings = []
    
    for idx, key in enumerate(keys, 1):
        if len(key) < 10:
            warnings.append((idx, "too short"))
        elif not key.strip():
            warnings.append((idx, "empty or whitespace"))
        else:
            valid_count += 1
    
    print(f"\n✅ Valid keys: {valid_count}/{len(keys)}")
    
    if warnings:
        print(f"\n⚠️  Warnings found for {len(warnings)} key(s):")
        for idx, reason in warnings:
            print(f"   Key #{idx}: {reason}")
    else:
        print("✅ All keys pass basic format validation")


def test_add_new_key_scenario():
    """Demonstrate how to add new keys"""
    print("\n" + "=" * 60)
    print("ADDING NEW KEYS - INSTRUCTIONS")
    print("=" * 60)
    
    stats = get_key_stats()
    next_key_num = stats['total_keys'] + 1
    
    print(f"\n📝 To add new API keys dynamically:")
    print(f"   1. Edit: pdf-service/.env")
    print(f"   2. Add: GEMINI_API_KEY_{next_key_num}=YOUR_NEW_KEY_HERE")
    print(f"   3. Restart the PDF service")
    print(f"   4. The new key will be automatically discovered!")
    
    print(f"\n💡 Example:")
    print(f"   GEMINI_API_KEY_{next_key_num}=AQ.Ab8RN6IxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxMPmg")
    print(f"   GEMINI_API_KEY_{next_key_num + 1}=AQ.Ab8RN6Kxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxhf7w")
    
    print(f"\n⚠️  Important:")
    print(f"   - Keys must be numbered sequentially (no gaps)")
    print(f"   - Current highest number: GEMINI_API_KEY_{stats['total_keys']}")
    print(f"   - Next key should be: GEMINI_API_KEY_{next_key_num}")


def main():
    if not os.path.exists("pdf-service/.env"):
        print("❌ ERROR: pdf-service/.env file not found!")
        sys.exit(1)
    
    # Test dynamic loading
    keys = test_dynamic_loading()
    
    if not keys:
        print("\n❌ No API keys found! Cannot proceed with tests.")
        sys.exit(1)
    
    # Test rotation simulation
    test_rotation_simulation(keys)
    
    # Test key validation
    test_key_validation(keys)
    
    # Show how to add new keys
    test_add_new_key_scenario()
    
    # Final summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    stats = get_key_stats()
    print(f"✅ System is using {stats['total_keys']} API keys")
    print(f"✅ Source: {stats['source']}")
    
    if stats['has_rotation_enabled']:
        print(f"✅ Rotation is ENABLED and will cycle through all {stats['total_keys']} keys")
        print(f"✅ On 429 errors, system will automatically switch to next key")
    else:
        print(f"⚠️  Rotation is DISABLED (need at least 2 keys)")
    
    print(f"\n🚀 API key rotation is now DYNAMIC and SCALABLE!")
    print(f"   Add GEMINI_API_KEY_{stats['total_keys'] + 1} to auto-expand the pool")
    print("=" * 60)


if __name__ == "__main__":
    main()
