# CLI Backend Selection & Comparison

Le CLI supporte maintenant la sélection de backend et la comparaison entre sources.

## Nouvelles Options

### `--backend` / `-b`
Sélectionne la source de données pour les taux de change.

**Valeurs possibles:**
- `bcc` (défaut) - Banque Centrale du Congo
- `oxr` - Open Exchange Rates

**Exemples:**
```bash
# Utiliser BCC (défaut)
bcc_exchange --list
bcc_exchange --backend bcc --list

# Utiliser OXR
bcc_exchange --backend oxr --list
bcc_exchange -b oxr 100 USD EUR
```

### `--compare` / `-c`
Compare les taux de change entre BCC et OXR.

**Exemples:**
```bash
# Comparaison synchrone
bcc_exchange --compare

# Comparaison asynchrone (plus rapide)
bcc_exchange --compare --async-mode
bcc_exchange -c -a
```

## Fonctionnalités

### 1. Sélection du Backend

Toutes les commandes supportent la sélection du backend:

```bash
# Lister les taux
bcc_exchange --backend oxr --list

# Convertir
bcc_exchange --backend oxr 100 USD EUR

# Mode interactif
bcc_exchange --backend oxr --interactive

# Mode async
bcc_exchange --backend oxr --async-mode 100 USD EUR
```

### 2. Comparaison des Backends

La comparaison affiche un tableau détaillé:

```
📊 Rate Comparison: BCC vs OXR
--------------------------------------------------------------------------------
Currency   BCC Rate        OXR Rate        Difference      %         
--------------------------------------------------------------------------------
EUR         3,150.2500      3,145.8900         4.3600     0.14%
GBP         3,680.5000      3,675.2100         5.2900     0.14%
USD         2,850.0000      2,847.5000         2.5000     0.09%
--------------------------------------------------------------------------------
Total common currencies: 15
```

**Colonnes:**
- **Currency**: Code de la devise
- **BCC Rate**: Taux BCC (en CDF)
- **OXR Rate**: Taux OXR (en CDF)
- **Difference**: Différence absolue
- **%**: Différence en pourcentage

### 3. Mode Async avec Backends

Le mode async fonctionne avec tous les backends:

```bash
# BCC async
bcc_exchange -a 100 USD EUR

# OXR async
bcc_exchange -b oxr -a 100 USD EUR

# Comparaison async (récupération parallèle)
bcc_exchange -c -a
```

**Avantage:** La comparaison async récupère les deux sources en parallèle, ce qui est plus rapide.

## Configuration

### Backend OXR

Pour utiliser OXR, définissez votre clé API:

```bash
export OXR_API_KEY="votre_clé_api"
```

Sans cette clé, les commandes OXR afficheront:
```
❌ Error: OXR API key is required, please set OXR_API_KEY environment variable
Note: OXR backend requires OXR_API_KEY environment variable
```

### Backend BCC

BCC ne nécessite aucune configuration, il fonctionne directement.

## Exemples d'Utilisation

### Comparer les taux avant une conversion

```bash
# 1. Comparer les sources
bcc_exchange --compare

# 2. Choisir le backend préféré
bcc_exchange --backend oxr 1000 USD CDF
```

### Utiliser OXR pour des conversions rapides

```bash
# Mode async + OXR
bcc_exchange -a -b oxr 500 EUR USD
```

### Vérifier les différences de taux

```bash
# Comparaison détaillée
bcc_exchange --compare

# Voir les taux individuels
bcc_exchange --backend bcc --list
bcc_exchange --backend oxr --list
```

## Architecture

### Backends Synchrones
- `BCCBankSource` - Scraping du site BCC
- `OXRBankSource` - API Open Exchange Rates

### Backends Asynchrones
- `AsyncBCCBankSource` - Version async de BCC
- `AsyncOXRBankSource` - Version async de OXR

### Fonctions CLI
- `sync_main()` - Gestion synchrone avec backend sélectionné
- `async_main()` - Gestion asynchrone avec backend sélectionné
- `sync_compare()` - Comparaison synchrone
- `async_compare()` - Comparaison asynchrone (parallèle)

## Notes

1. **Performance**: Le mode async est recommandé pour la comparaison car il récupère les deux sources en parallèle.

2. **Fiabilité**: BCC scrape le site web, OXR utilise une API. OXR peut être plus stable mais nécessite une clé API.

3. **Taux de base**: OXR utilise USD comme base par défaut, mais le CLI le convertit automatiquement en CDF pour la cohérence avec BCC.

4. **Mode interactif**: Disponible uniquement en mode synchrone, pas en mode async.
