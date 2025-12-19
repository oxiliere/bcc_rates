# CLI Usage Examples

## Basic Usage

### List all rates (BCC by default)
```bash
bcc_exchange --list
```

### Convert currency using BCC backend
```bash
bcc_exchange 100 USD EUR
bcc_exchange 1000 EUR CDF
```

## Backend Selection

### Use OXR backend
```bash
# List OXR rates
bcc_exchange --backend oxr --list

# Convert using OXR
bcc_exchange --backend oxr 100 USD EUR
bcc_exchange -b oxr 50 GBP CDF
```

### Use BCC backend (explicit)
```bash
bcc_exchange --backend bcc --list
bcc_exchange -b bcc 100 USD EUR
```

## Compare Backends

### Compare rates from both sources
```bash
# Synchronous comparison
bcc_exchange --compare

# Async comparison (faster)
bcc_exchange --compare --async-mode
bcc_exchange -c -a
```

This will show a detailed comparison table with:
- Rates from both BCC and OXR
- Absolute difference
- Percentage difference

## Interactive Mode

### Start interactive mode with BCC
```bash
bcc_exchange --interactive
bcc_exchange -i
```

### Start interactive mode with OXR
```bash
bcc_exchange --backend oxr --interactive
bcc_exchange -b oxr -i
```

## Async Mode

### Use async mode for faster fetching
```bash
# With BCC
bcc_exchange --async-mode 100 USD EUR
bcc_exchange -a 100 USD EUR

# With OXR
bcc_exchange --backend oxr --async-mode 100 USD EUR
bcc_exchange -b oxr -a 100 USD EUR
```

## Quiet Mode

### Get only the conversion result (useful for scripts)
```bash
bcc_exchange --quiet 100 USD EUR
bcc_exchange -q 100 USD EUR

# Combine with backend selection
bcc_exchange -q -b oxr 100 USD EUR
```

## Combined Examples

```bash
# Async + OXR + Quiet
bcc_exchange -a -b oxr -q 100 USD EUR

# Compare with async mode
bcc_exchange --compare --async-mode

# List OXR rates in async mode
bcc_exchange -b oxr -a --list
```

## Environment Setup

For OXR backend, set your API key:
```bash
export OXR_API_KEY="your_api_key_here"
```

Then use OXR commands:
```bash
bcc_exchange --backend oxr --list
bcc_exchange --compare
```
