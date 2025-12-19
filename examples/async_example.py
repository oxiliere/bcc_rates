"""
Example demonstrating async usage of BCC and OXR bank sources.
"""
import asyncio
from bcc_rates import AsyncBCCBankSource, AsyncOXRBankSource


async def fetch_bcc_rates():
    """Fetch rates from BCC asynchronously."""
    print("=== Fetching BCC Rates (Async) ===")
    bcc = AsyncBCCBankSource()
    
    rates = await bcc.sync(cache=True)
    print(f"Total currencies: {len(rates)}")
    
    usd = await bcc.get_value("USD")
    print(f"USD: {usd.amount} CDF")
    
    eur = await bcc.get_value("EUR")
    print(f"EUR: {eur.amount} CDF")
    
    multiple = await bcc.get_values(["USD", "EUR", "GBP"])
    print(f"Multiple currencies: {[(r.currency, r.amount) for r in multiple]}")
    

async def fetch_oxr_rates():
    """Fetch rates from OXR asynchronously."""
    print("\n=== Fetching OXR Rates (Async) ===")
    try:
        oxr = AsyncOXRBankSource()
        
        await oxr.sync(cache=True)
        oxr.set_cdf_as_base()
        
        usd = await oxr.get_value("USD")
        print(f"USD: {usd.amount}")
        
        eur = await oxr.get_value("EUR")
        print(f"EUR: {eur.amount}")
        
        cdf = await oxr.get_value("CDF")
        print(f"CDF: {cdf.amount}")
        
        all_rates = await oxr.get_values()
        print(f"Total currencies: {len(all_rates)}")
        
    except ValueError as e:
        print(f"Error: {e}")
        print("Make sure to set OXR_API_KEY environment variable")


async def fetch_both_parallel():
    """Fetch rates from both sources in parallel."""
    print("\n=== Fetching Both Sources in Parallel ===")
    
    try:
        bcc_task = fetch_bcc_rates()
        oxr_task = fetch_oxr_rates()
        
        await asyncio.gather(bcc_task, oxr_task)
        print("\n✓ Both sources fetched successfully in parallel!")
        
    except Exception as e:
        print(f"Error during parallel fetch: {e}")


async def main():
    """Main async function."""
    print("Starting async examples...\n")
    
    await fetch_bcc_rates()
    await fetch_oxr_rates()
    await fetch_both_parallel()
    
    print("\nDone!")


if __name__ == "__main__":
    asyncio.run(main())
