# Rule gallery

Ready-made rules live under `turboclean.contrib` and ship with the package.

## FinTech

```python
from turboclean import DataPurityEngine
from turboclean.contrib import AmountBoundsCleaner, IsoDateCleaner

engine = DataPurityEngine()
engine.load("transactions.csv")
engine.pipe(AmountBoundsCleaner("amount"))
engine.pipe(IsoDateCleaner("posted_date"))
engine.write("clean.parquet")
```

## GPS / IoT

```python
from turboclean.contrib import GpsCoordinateCleaner

engine.pipe(GpsCoordinateCleaner("latitude", "longitude"))
```

## Semi-structured JSON in a column

```yaml
# config.yaml
- type: json_extract
  column: payload
  keys: ["user_id", "event"]
```

```bash
turboclean clean events.csv clean.parquet --config config.yaml
```

## PII redaction (offline regex)

```yaml
- type: pii_redact
  column: notes
  redact_email: true
  redact_phone: true
```

Contribute new gallery rules via pull request — keep dependencies optional.