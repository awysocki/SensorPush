#!/usr/bin/env python3
"""
Simple diagnostic script to pull gateways from SensorPush and display them.
Usage:
    set SENSORPUSH_EMAIL=your_email@example.com
    set SENSORPUSH_PASSWORD=your_account_token
    python pull_gateways.py
"""

import json
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from sensorpush_api import SensorPushClient

def main():
    email = os.environ.get("SENSORPUSH_EMAIL", "").strip()
    password = os.environ.get("SENSORPUSH_PASSWORD", "").strip()
    
    if not email or not password:
        print("ERROR: Missing credentials")
        print("\nSet these environment variables:")
        print("  set SENSORPUSH_EMAIL=your_email")
        print("  set SENSORPUSH_PASSWORD=your_password")
        print("\nThen run this script again")
        return
    
    print("=" * 100)
    print("SENSORPUSH GATEWAY PULL - DIAGNOSTIC")
    print("=" * 100)
    print(f"\nConnecting as: {email}")
    
    try:
        client = SensorPushClient(email=email, account_token=password)
        
        print("\nFetching gateways from SensorPush API...")
        gateways = client.list_gateways()
        
        print("\n" + "=" * 100)
        print("RAW GATEWAY DATA")
        print("=" * 100)
        print(json.dumps(gateways, indent=2, default=str))
        
        print("\n" + "=" * 100)
        print("GATEWAY ANALYSIS")
        print("=" * 100)
        
        if not isinstance(gateways, dict):
            print(f"ERROR: Expected dict, got {type(gateways).__name__}")
            return
        
        print(f"\nTotal gateways returned: {len(gateways)}")
        
        if len(gateways) == 0:
            print("No gateways found!")
            return
        
        print("\n" + "-" * 100)
        for i, (gateway_id, gateway_data) in enumerate(gateways.items(), 1):
            print(f"\nGateway #{i}:")
            print(f"  Gateway ID (key): {gateway_id}")
            print(f"  Type: {type(gateway_id).__name__}")
            
            if isinstance(gateway_data, dict):
                print(f"  Name: {gateway_data.get('name', 'N/A')}")
                print(f"  All fields:")
                for key, value in gateway_data.items():
                    if isinstance(value, (dict, list)):
                        print(f"    {key}: {type(value).__name__}")
                    else:
                        print(f"    {key}: {value}")
            else:
                print(f"  Data type: {type(gateway_data).__name__}")
                print(f"  Data: {gateway_data}")
        
        print("\n" + "=" * 100)
        print("KEY FINDINGS")
        print("=" * 100)
        
        # Check for duplicates by name
        names = {}
        for gateway_id, gateway_data in gateways.items():
            if isinstance(gateway_data, dict):
                name = gateway_data.get("name", str(gateway_id))
                if name not in names:
                    names[name] = []
                names[name].append(gateway_id)
        
        print(f"\nGateways by name:")
        for name, ids in sorted(names.items()):
            if len(ids) == 1:
                print(f"  '{name}': 1 gateway (ID: {ids[0]})")
            else:
                print(f"  '{name}': {len(ids)} gateways")
                for gw_id in ids:
                    print(f"    - ID: {gw_id}")
        
        print("\n" + "=" * 100)
        print("WHAT THIS TELLS US")
        print("=" * 100)
        
        if len(gateways) == 1:
            print("\n✓ Only 1 gateway returned by API")
            print("  → If you're seeing 2 in the plugin, it's a deletion issue")
            print("  → Or ISY node name not updating")
        else:
            print(f"\n⚠ Multiple gateways returned by API ({len(gateways)})")
            print("  → Check if 'New Gateway 1' and 'Laundry Room' have same or different IDs")
            if len(set(names.keys())) < len(gateways):
                print("  → Some gateways share the same name!")
            else:
                print("  → All gateways have different names")
        
        print("\n")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
