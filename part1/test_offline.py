# Quick sanity check without hitting the network. Run: python test_offline.py
from crawler.parser import parse_html
from crawler.metadata import extract_metadata
from crawler.classifier import classify_topics

html = """<html><head><title>Test Toaster</title><meta name="description" content="Best toaster for kitchen."/></head><body><h1>Toaster Review</h1><p>Kitchen appliance toaster.</p></body></html>"""
soup = parse_html(html)
meta = extract_metadata(soup)
topics = classify_topics(meta)
assert meta.title == "Test Toaster"
assert "toaster" in topics or "kitchen" in topics
print("title:", meta.title)
print("topics:", topics)
print("OK")
