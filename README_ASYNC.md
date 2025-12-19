# Async Backend Documentation

Ce projet supporte maintenant les backends asynchrones pour améliorer les performances lors de la récupération des taux de change.

## Classes disponibles

### Synchrones
- `BCCBankSource` - Source synchrone pour les taux BCC
- `OXRBankSource` - Source synchrone pour les taux Open Exchange Rates

### Asynchrones
- `AsyncBCCBankSource` - Source asynchrone pour les taux BCC
- `AsyncOXRBankSource` - Source asynchrone pour les taux Open Exchange Rates

## Utilisation

### Backend Synchrone (existant)

```python
from bcc_rates import BCCBankSource, OXRBankSource

# BCC
bcc = BCCBankSource()
rates = bcc.sync(cache=True)
usd = bcc.get_value("USD")

# OXR
oxr = OXRBankSource()
oxr.sync(cache=True)
oxr.set_cdf_as_base()
eur = oxr.get_value("EUR")
```

### Backend Asynchrone (nouveau)

```python
import asyncio
from bcc_rates import AsyncBCCBankSource, AsyncOXRBankSource

async def fetch_rates():
    # BCC
    bcc = AsyncBCCBankSource()
    rates = await bcc.sync(cache=True)
    usd = await bcc.get_value("USD")
    
    # OXR
    oxr = AsyncOXRBankSource()
    await oxr.sync(cache=True)
    oxr.set_cdf_as_base()
    eur = await oxr.get_value("EUR")

asyncio.run(fetch_rates())
```

### Récupération parallèle

```python
import asyncio
from bcc_rates import AsyncBCCBankSource, AsyncOXRBankSource

async def fetch_all():
    bcc = AsyncBCCBankSource()
    oxr = AsyncOXRBankSource()
    
    # Récupérer les deux sources en parallèle
    bcc_rates, oxr_rates = await asyncio.gather(
        bcc.sync(cache=True),
        oxr.sync(cache=True)
    )
    
    return bcc_rates, oxr_rates

asyncio.run(fetch_all())
```

## Avantages des backends async

1. **Performance** - Récupération parallèle de plusieurs sources
2. **Non-bloquant** - Ne bloque pas l'event loop
3. **Scalabilité** - Gère mieux les multiples requêtes simultanées
4. **Intégration** - Compatible avec les frameworks async (FastAPI, aiohttp, etc.)

## Configuration OXR

Pour utiliser Open Exchange Rates, définissez la variable d'environnement:

```bash
export OXR_API_KEY="votre_clé_api"
```

## Exemple complet

Voir `examples/async_example.py` pour un exemple complet d'utilisation.

```bash
python examples/async_example.py
```

## Dépendances

Les backends async nécessitent:
- `aiohttp` - Pour les requêtes HTTP asynchrones
- `asyncio` - Inclus dans Python 3.7+
