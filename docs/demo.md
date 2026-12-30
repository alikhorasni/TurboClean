# Recording a terminal demo

A 10–15 second recording drives most OSS traction for CLI tools.

## Suggested script

```bash
pip install turboclean
curl -L -o dirty.csv https://example.com/sample-dirty.csv  # or use example/fraud.csv
turboclean profile dirty.csv
turboclean clean dirty.csv clean.parquet --auto-magic --verbose
```

## asciinema

```bash
asciinema rec turboclean-demo.cast
# run commands above
exit
asciinema upload turboclean-demo.cast
```

Embed in README:

```markdown
[![asciicast](https://asciinema.org/a/XXXXXX.svg)](https://asciinema.org/a/XXXXXX)
```

## GIF (optional)

Use [agg](https://github.com/asciinema/agg) or [vhs](https://github.com/charmbracelet/vhs) to convert the cast to GIF for social posts.