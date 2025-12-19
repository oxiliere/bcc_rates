#!/usr/bin/env python3
"""
Quick test script to verify CLI backend functionality
"""
from bcc_rates import BCCBankSource, OXRBankSource

def test_bcc():
    """Test BCC backend."""
    print("Testing BCC Backend...")
    try:
        bcc = BCCBankSource()
        rates = bcc.sync()
        print(f"✅ BCC: Loaded {len(rates)} rates")
        
        usd = bcc.get_value("USD")
        print(f"   USD rate: {usd.amount} CDF")
        return True
    except Exception as e:
        print(f"❌ BCC Error: {e}")
        return False

def test_oxr():
    """Test OXR backend."""
    print("\nTesting OXR Backend...")
    try:
        oxr = OXRBankSource()
        rates = oxr.sync()
        oxr.set_cdf_as_base()
        rates = oxr.get_values()
        print(f"✅ OXR: Loaded {len(rates)} rates")
        
        usd = oxr.get_value("USD")
        print(f"   USD rate: {usd.amount}")
        return True
    except ValueError as e:
        print(f"⚠️  OXR Error: {e}")
        print("   Note: Set OXR_API_KEY environment variable to test OXR")
        return False
    except Exception as e:
        print(f"❌ OXR Error: {e}")
        return False

def test_comparison():
    """Test comparison between backends."""
    print("\nTesting Backend Comparison...")
    try:
        bcc = BCCBankSource()
        oxr = OXRBankSource()
        
        bcc_rates = bcc.sync()
        oxr_rates = oxr.sync()
        oxr.set_cdf_as_base()
        oxr_rates = oxr.get_values()
        
        # Find common currencies
        bcc_dict = {r.currency: r.amount for r in bcc_rates}
        oxr_dict = {r.currency: r.amount for r in oxr_rates}
        common = set(bcc_dict.keys()) & set(oxr_dict.keys())
        
        print(f"✅ Comparison: {len(common)} common currencies")
        
        # Show sample comparison
        if "USD" in common:
            bcc_usd = float(bcc_dict["USD"])
            oxr_usd = float(oxr_dict["USD"])
            diff = abs(bcc_usd - oxr_usd)
            print(f"   USD: BCC={bcc_usd:.4f}, OXR={oxr_usd:.4f}, Diff={diff:.4f}")
        
        return True
    except ValueError as e:
        print(f"⚠️  Comparison skipped: {e}")
        return False
    except Exception as e:
        print(f"❌ Comparison Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("CLI Backend Test Suite")
    print("=" * 60)
    
    results = []
    results.append(("BCC", test_bcc()))
    results.append(("OXR", test_oxr()))
    results.append(("Comparison", test_comparison()))
    
    print("\n" + "=" * 60)
    print("Test Results:")
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name:<15} {status}")
    print("=" * 60)
