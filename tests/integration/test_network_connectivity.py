#!/usr/bin/env python3
"""
Test network connectivity to RDS instance.
Usage: python scripts/test_network_connectivity.py
"""

import socket
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from bike_builder.config import BikeBuilderConfig


def test_network_connectivity():
    """Test basic network connectivity to the RDS instance."""
    
    print("🌐 Network Connectivity Test")
    print("=" * 50)
    
    # Load configuration
    config = BikeBuilderConfig()
    
    host = config.database.host
    port = config.database.port
    
    print(f"Testing connection to: {host}:{port}")
    
    if not host:
        print("❌ No database host configured!")
        return False
    
    try:
        # Test basic TCP connectivity
        print("🔌 Testing TCP connection...")
        
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)  # 10 second timeout
        
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print("✅ TCP connection successful!")
            print("   The RDS instance is reachable on the network.")
            return True
        else:
            print(f"❌ TCP connection failed (error code: {result})")
            print("   Possible issues:")
            print("   - RDS instance is not running")
            print("   - Security group doesn't allow connections from your IP")
            print("   - Network connectivity issues")
            print("   - Incorrect hostname or port")
            return False
            
    except socket.gaierror as e:
        print(f"❌ DNS resolution failed: {e}")
        print("   The hostname cannot be resolved.")
        print("   Check if the RDS endpoint is correct.")
        return False
        
    except Exception as e:
        print(f"❌ Network test failed: {e}")
        return False


def test_dns_resolution():
    """Test DNS resolution for the RDS endpoint."""
    
    config = BikeBuilderConfig()
    host = config.database.host
    
    if not host:
        return False
    
    print(f"\n🔍 DNS Resolution Test for: {host}")
    
    try:
        import socket
        ip_address = socket.gethostbyname(host)
        print(f"✅ DNS resolved to: {ip_address}")
        return True
    except socket.gaierror as e:
        print(f"❌ DNS resolution failed: {e}")
        return False


def main():
    """Main function."""
    
    dns_ok = test_dns_resolution()
    network_ok = test_network_connectivity()
    
    print("\n" + "=" * 50)
    
    if dns_ok and network_ok:
        print("🎉 Network connectivity tests passed!")
        print("\nThe RDS instance is reachable. Database connection issues")
        print("are likely related to authentication, SSL, or database configuration.")
        print("\nNext steps:")
        print("1. Verify database credentials are correct")
        print("2. Check if the database exists")
        print("3. Verify SSL configuration")
        print("4. Check RDS security group allows PostgreSQL connections")
    else:
        print("💥 Network connectivity tests failed!")
        print("\nTroubleshooting steps:")
        print("1. Verify the RDS endpoint hostname is correct")
        print("2. Check if the RDS instance is running")
        print("3. Verify security group allows inbound connections on port 5432")
        print("4. Check if your IP address is whitelisted")
        print("5. Verify VPC and subnet configuration if using private subnets")


if __name__ == "__main__":
    main()