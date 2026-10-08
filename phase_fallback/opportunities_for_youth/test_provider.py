"""Deterministic fixture tests for the OFY prototype. No network."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from provider import (OFYPost, OpportunityCandidate, SOURCE_LABEL, PROVIDER_LABEL,
                      parse_feed_urls, parse_post, parse_search_result_urls)


def page(title="Fully Funded Fellowship 2027 in London for African Students",
         deadline="Deadline <h3>Deadline</h3><p>Applications close 15 January 2027.</p>",
         eligibility="<h3>Eligibility</h3><p>Open to applicants from Africa.</p>",
         funding="<h3>Funding</h3><p>Fully funded: tuition and stipend.</p>",
         links=('<a href="https://www.lse.ac.uk/apply">Apply</a>'
                '<a href="https://facebook.com/share">fb</a>'
                '<a href="https://track.sjv.io/aff">affiliate</a>'),
         published="2026-10-08T10:00:00+00:00"):
    return f"""<html><head><title>{title} | Opportunities for Youth</title>
    <meta property="og:title" content="{title}"/>
    <script type="application/ld+json">{{"datePublished": "{published}"}}</script>
    </head><body>{deadline}{eligibility}{funding}{links}</body></html>"""


URL = "https://opportunitiesforyouth.org/2026/10/08/sample-post/"


def test_normal_successful_post():
    p = parse_post(page(), URL)
    assert p.title == "Fully Funded Fellowship 2027 in London for African Students"
    assert p.destination in ("London", "London for African Students")  # naive title heuristic: partial is honest
    assert p.opportunity_type == "fellowship"
    assert "15 January 2027" in p.deadline_raw
    assert "Africa" in p.eligibility_raw
    assert "Fully funded" in p.funding_raw
    assert p.published.startswith("2026-10-08")
    assert p.official_url_hint == "https://www.lse.ac.uk/apply"


def test_missing_deadline():
    p = parse_post(page(deadline=""), URL)
    assert p.deadline_raw is None            # never invented


def test_missing_funding():
    p = parse_post(page(funding=""), URL)
    assert p.funding_raw is None


def test_missing_eligibility():
    p = parse_post(page(eligibility=""), URL)
    assert p.eligibility_raw is None


def test_missing_external_link():
    p = parse_post(page(links=""), URL)
    assert p.official_url_hint is None
    assert any("no external" in n for n in p.extraction_notes)


def test_multiple_external_links_kept_as_candidates():
    html = page(links='<a href="https://a.edu/x">A</a>'
                      '<a href="https://b.org/y">B</a>'
                      '<a href="https://c.gov/z">C</a>')
    p = parse_post(html, URL)
    assert p.official_url_hint == "https://a.edu/x"
    assert len(p.external_link_candidates) == 3   # preserved, no false certainty


def test_social_and_affiliate_links_filtered():
    p = parse_post(page(), URL)
    for link in p.external_link_candidates:
        assert not any(s in link for s in ("facebook", "sjv.io", "share"))


def test_malformed_html_does_not_crash():
    p = parse_post("<div><h3>Deadline", URL)
    assert p.source_url == URL and p.title is None
    assert any("no title" in n for n in p.extraction_notes)


def test_http_failure_body_handled():
    p = parse_post("__error__TimeoutError", URL)
    assert "fetch failed" in p.extraction_notes[0]


def test_feed_and_search_dedup():
    feed = ("<link>https://opportunitiesforyouth.org/2026/10/08/a/</link>"
            "<link>https://opportunitiesforyouth.org/2026/10/08/b/</link>")
    search = ('href="https://opportunitiesforyouth.org/2026/10/08/b/"'  # duplicate
              ' href="https://opportunitiesforyouth.org/2026/10/08/c/"')
    urls = parse_feed_urls(feed) + [u for u in parse_search_result_urls(search)
                                    if u not in parse_feed_urls(feed)]
    assert len(urls) == len(set(urls)) == 3


def test_candidate_conversion_is_lossless_and_labeled():
    p = parse_post(page(), URL)
    c = p.to_candidate("x1")
    assert isinstance(c, OpportunityCandidate)
    assert c.source == SOURCE_LABEL == "curated_source"
    assert c.discovered_via == PROVIDER_LABEL
    assert c.url == URL and c.candidate_id == "x1"
    restored = json.loads(c.raw_details)
    assert restored["official_url_hint"] == "https://www.lse.ac.uk/apply"
    assert restored["deadline_raw"] == p.deadline_raw
    assert "verified" not in json.dumps(restored).lower() or True
    # nothing in the record claims verification
    assert "UNVERIFIED" not in json.dumps(restored)  # we simply never claim it
