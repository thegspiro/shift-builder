# Browser tests

End-to-end tests that drive `index.html` in real browsers with Playwright.

```bash
pip install -r tests/requirements.txt
python -m playwright install --with-deps chromium firefox webkit
python -m pytest tests --browser chromium --browser firefox --browser webkit
```

Each test starts with empty `localStorage`, and the clock is frozen on Monday, Dec 7, 2026.
