"""Static HTML/CSS/JS rendering. Every generated string either comes from
validated configuration (escaped before embedding) or is fixed module
markup. No template engine, no eval, no network access.
"""

from __future__ import annotations

from .jsonld import local_business_json_ld, organization_json_ld, product_json_ld
from .security import escape_html, escape_json_ld

LANG = "en"


def _json_ld_script(payload: dict) -> str:
    return f'<script type="application/ld+json">\n{escape_json_ld(payload)}\n</script>'


def _head(*, title: str, description: str, canonical_url: str, og_image: str | None, extra: str = "") -> str:
    og_image_tag = f'\n    <meta property="og:image" content="{escape_html(og_image)}">' if og_image else ""
    return f"""\
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{escape_html(title)}</title>
    <meta name="description" content="{escape_html(description)}">
    <link rel="canonical" href="{escape_html(canonical_url)}">
    <link rel="stylesheet" href="/assets/styles.css">
    <meta property="og:type" content="website">
    <meta property="og:title" content="{escape_html(title)}">
    <meta property="og:description" content="{escape_html(description)}">
    <meta property="og:url" content="{escape_html(canonical_url)}">{og_image_tag}
{extra}"""


def _nav(config) -> str:
    site = config.site
    items = [
        ("/", "Home"),
        ("/catalog/", "Catalog"),
        ("/faq/", "FAQ"),
        (site["contact_path"], "About &amp; Contact"),
    ]
    links = "\n".join(f'      <li><a href="{escape_html(href)}">{text}</a></li>' for href, text in items)
    return f"""\
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap">
      <a class="brand" href="/">{escape_html(site["name"])}</a>
      <nav aria-label="Primary">
        <ul>
{links}
        </ul>
      </nav>
    </div>
  </header>"""


def _footer(config) -> str:
    site = config.site
    policies = config.policies or {}
    handoff = config.human_handoff
    lines = []
    if policies.get("privacy_url"):
        lines.append(f'<li><a href="{escape_html(policies["privacy_url"])}">Privacy policy</a></li>')
    if policies.get("terms_url"):
        lines.append(f'<li><a href="{escape_html(policies["terms_url"])}">Terms</a></li>')
    for link in config.platform_links:
        lines.append(
            f'<li><a href="{escape_html(link["url"])}" rel="noopener noreferrer">'
            f'{escape_html(link["platform"])}</a></li>'
        )
    policy_html = "\n      ".join(lines) if lines else ""
    handoff_line = ""
    if handoff.get("url"):
        hours_suffix = f' &middot; {escape_html(handoff["hours_text"])}' if handoff.get("hours_text") else ""
        handoff_line = (
            f'<p>Questions? <a href="{escape_html(handoff["url"])}">{escape_html(handoff["label"])}</a>'
            f"{hours_suffix}</p>"
        )
    return f"""\
  <footer class="site-footer">
    <div class="wrap">
      <p>{escape_html(site["legal_name"])}</p>
      {handoff_line}
      <ul class="policy-links">
      {policy_html}
      </ul>
    </div>
  </footer>"""


def page(config, *, title: str, description: str, path: str, og_image: str | None, body: str, json_ld: list[dict] | None = None) -> str:
    canonical_url = config.site["canonical_url"].rstrip("/") + path
    json_ld_html = "\n".join(_json_ld_script(p) for p in (json_ld or []))
    head = _head(title=title, description=description, canonical_url=canonical_url, og_image=og_image, extra=json_ld_html)
    return f"""<!DOCTYPE html>
<html lang="{LANG}">
<head>
{head}
</head>
<body>
{_nav(config)}
  <main id="main">
{body}
  </main>
{_footer(config)}
</body>
</html>
"""


def render_home(config) -> str:
    site = config.site
    products_preview = "\n".join(
        f'      <li><a href="/products/{p["id"]}/">{escape_html(p["name"])}</a></li>' for p in config.products[:6]
    )
    body = f"""\
    <h1>{escape_html(site["name"])}</h1>
    <p class="lede">{escape_html(site["description"])}</p>
    <section aria-labelledby="featured-heading">
      <h2 id="featured-heading">Featured items</h2>
      <ul class="product-list">
{products_preview}
      </ul>
      <p><a href="/catalog/">Browse the full catalog</a></p>
    </section>"""
    json_ld: list[dict] = [organization_json_ld(site, config.platform_links)]
    if config.local_presence.get("enabled"):
        json_ld = [local_business_json_ld(site, config.platform_links, config.local_presence)]
    return page(
        config,
        title=site["name"],
        description=site["description"],
        path="/",
        og_image=site.get("image_url") or site.get("logo_url"),
        body=body,
        json_ld=json_ld,
    )


def render_catalog_index(config) -> str:
    site = config.site
    if config.collections:
        items = "\n".join(
            f'      <li><a href="/catalog/{c["id"]}/">{escape_html(c["name"])}</a></li>' for c in config.collections
        )
        listing = f'<ul class="collection-list">\n{items}\n    </ul>'
    else:
        items = "\n".join(
            f'      <li><a href="/products/{p["id"]}/">{escape_html(p["name"])}</a></li>' for p in config.products
        )
        listing = f'<ul class="product-list">\n{items}\n    </ul>'
    body = f"""\
    <h1>Catalog</h1>
    {listing}"""
    return page(
        config,
        title=f'Catalog — {site["name"]}',
        description=f'Browse the {site["name"]} catalog.',
        path="/catalog/",
        og_image=site.get("image_url") or site.get("logo_url"),
        body=body,
    )


def render_collection(config, collection: dict) -> str:
    site = config.site
    products_by_id = {p["id"]: p for p in config.products}
    items = "\n".join(
        f'      <li><a href="/products/{pid}/">{escape_html(products_by_id[pid]["name"])}</a></li>'
        for pid in collection["product_ids"]
    )
    body = f"""\
    <h1>{escape_html(collection["name"])}</h1>
    <ul class="product-list">
{items}
    </ul>"""
    return page(
        config,
        title=f'{collection["name"]} — {site["name"]}',
        description=f'{collection["name"]} at {site["name"]}.',
        path=f'/catalog/{collection["id"]}/',
        og_image=site.get("image_url") or site.get("logo_url"),
        body=body,
    )


def render_product(config, product: dict) -> str:
    site = config.site
    attrs = "".join(
        f"<tr><th scope=\"row\">{escape_html(k)}</th><td>{escape_html(v)}</td></tr>"
        for k, v in product.get("attributes", {}).items()
    )
    attrs_html = f'<table class="attributes"><tbody>{attrs}</tbody></table>' if attrs else ""
    body = f"""\
    <article>
      <h1>{escape_html(product["name"])}</h1>
      <img src="{escape_html(product["image_url"])}" alt="{escape_html(product["name"])}" width="640" height="640" loading="lazy">
      <p class="price">{escape_html(product["price_display"])}</p>
      <p class="availability">{escape_html(product["availability_display"])}</p>
      <p>{escape_html(product["description"])}</p>
      {attrs_html}
      <p>
        <a class="cta" href="{escape_html(product["purchase_url"])}" rel="noopener noreferrer">
          Buy on {escape_html(_marketplace_label(product["purchase_url"]))} (opens in a new destination)
        </a>
      </p>
    </article>"""
    return page(
        config,
        title=f'{product["name"]} — {site["name"]}',
        description=product["description"],
        path=f'/products/{product["id"]}/',
        og_image=product["image_url"],
        body=body,
        json_ld=[product_json_ld(product, site)],
    )


def _marketplace_label(url: str) -> str:
    from urllib.parse import urlsplit

    host = urlsplit(url).hostname or ""
    parts = host.split(".")
    label = parts[-2] if len(parts) >= 2 else host
    return label.capitalize()


def render_about(config) -> str:
    site = config.site
    policies = config.policies or {}
    handoff = config.human_handoff
    local = config.local_presence

    policy_items = []
    if policies.get("shipping"):
        policy_items.append(f"<dt>Shipping</dt><dd>{escape_html(policies['shipping'])}</dd>")
    if policies.get("returns"):
        policy_items.append(f"<dt>Returns</dt><dd>{escape_html(policies['returns'])}</dd>")
    policy_html = f"<dl>{''.join(policy_items)}</dl>" if policy_items else ""

    local_html = ""
    if local.get("enabled"):
        local_lines = []
        if local.get("address"):
            local_lines.append(f"<p>{escape_html(local['address'])}</p>")
        if local.get("service_area"):
            local_lines.append(f"<p>Service area: {escape_html(local['service_area'])}</p>")
        if local.get("hours"):
            local_lines.append(f"<p>Hours: {escape_html(local['hours'])}</p>")
        local_html = "\n      ".join(local_lines)

    email_html = _render_email_capture(config)

    body = f"""\
    <h1>About &amp; contact</h1>
    <p>{escape_html(site["description"])}</p>
    {local_html}
    <h2>Contact</h2>
    <p><a href="{escape_html(handoff["url"])}">{escape_html(handoff["label"])}</a>
    {f" &middot; {escape_html(handoff['hours_text'])}" if handoff.get("hours_text") else ""}</p>
    <h2>Policies</h2>
    {policy_html if policy_html else "<p>No published policy text is configured yet.</p>"}
    {email_html}"""
    return page(
        config,
        title=f'About &amp; contact — {site["name"]}',
        description=f'Contact and policy information for {site["name"]}.',
        path=site["contact_path"],
        og_image=site.get("image_url") or site.get("logo_url"),
        body=body,
    )


def _render_email_capture(config) -> str:
    ec = config.email_capture
    if not ec.get("enabled"):
        return '<h2>Email updates</h2>\n    <p>Email signup is not configured for this site yet.</p>'
    return f"""\
    <h2>Email updates</h2>
    <form class="email-capture" action="{escape_html(ec["endpoint_url"])}" method="post">
      <label for="email-capture-address">Email address</label>
      <input id="email-capture-address" name="email" type="email" required autocomplete="email">
      <div class="consent">
        <input id="email-capture-consent" name="consent" type="checkbox" required>
        <label for="email-capture-consent">{escape_html(ec["consent_text"])}
          (<a href="{escape_html(ec["privacy_url"])}">privacy policy</a>)</label>
      </div>
      <button type="submit">Sign up</button>
      <p class="form-success" hidden>{escape_html(ec["success_text"])}</p>
      <p class="form-error" hidden>{escape_html(ec["error_text"])}</p>
    </form>"""


def render_faq(config) -> str:
    site = config.site
    handoff = config.human_handoff
    entries_html = []
    for entry in config.faq:
        aliases_attr = escape_html("|".join(a.strip().lower() for a in entry["aliases"]))
        question_attr = escape_html(entry["question"].strip().lower())
        entries_html.append(
            f"""\
      <details data-faq-id="{escape_html(entry["id"])}" data-question="{question_attr}" data-aliases="{aliases_attr}">
        <summary>{escape_html(entry["question"])}</summary>
        <div id="faq-answer-{escape_html(entry["id"])}">
          <p>{escape_html(entry["answer"])}</p>
        </div>
      </details>"""
        )
    entries_block = "\n".join(entries_html) if entries_html else "<p>No approved FAQ entries are configured yet.</p>"

    handoff_html = ""
    if handoff.get("url"):
        hours = f" ({escape_html(handoff['hours_text'])})" if handoff.get("hours_text") else ""
        handoff_html = (
            f'<a href="{escape_html(handoff["url"])}">{escape_html(handoff["label"])}</a>{hours}'
        )

    body = f"""\
    <h1>Frequently asked questions</h1>
    <p>This is an approved-answer FAQ widget with human handoff. It answers only from the fixed content below and
      never generates new answers.</p>
    <form id="faq-search-form" action="/faq/" method="get">
      <label for="faq-search-input">Ask a question</label>
      <input id="faq-search-input" name="q" type="search" autocomplete="off">
      <button type="submit">Find answer</button>
      <button type="reset" id="faq-search-reset">Clear</button>
    </form>
    <p id="faq-status" role="status" aria-live="polite"></p>
    <div id="faq-handoff" class="faq-handoff" hidden>
      <p>We do not have an approved answer that matches. {handoff_html}</p>
    </div>
    <div id="faq-entries">
{entries_block}
    </div>
    <script src="/assets/faq.js" defer></script>"""
    return page(
        config,
        title=f'FAQ — {site["name"]}',
        description=f'Frequently asked questions for {site["name"]}, answered from approved content only.',
        path="/faq/",
        og_image=site.get("image_url") or site.get("logo_url"),
        body=body,
    )


def render_404(config) -> str:
    site = config.site
    body = f"""\
    <h1>Page not found</h1>
    <p>The page you requested does not exist. <a href="/">Return to the {escape_html(site["name"])} home page</a>.</p>"""
    return page(
        config,
        title=f'Page not found — {site["name"]}',
        description="The requested page was not found.",
        path="/404.html",
        og_image=None,
        body=body,
    )


STYLES_CSS = """\
:root {
  --color-bg: #ffffff;
  --color-text: #1a1a1a;
  --color-accent: #1a5fb4;
  --font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: var(--font-family);
  color: var(--color-text);
  background: var(--color-bg);
  line-height: 1.5;
}
.wrap { max-width: 60rem; margin: 0 auto; padding: 1rem; }
.skip-link {
  position: absolute;
  left: -999px;
  top: 0;
  background: #000;
  color: #fff;
  padding: 0.5rem 1rem;
  z-index: 10;
}
.skip-link:focus { left: 0; }
.site-header .wrap, .site-footer .wrap { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; justify-content: space-between; }
nav ul { list-style: none; display: flex; gap: 1rem; padding: 0; margin: 0; }
main { max-width: 60rem; margin: 0 auto; padding: 1rem; }
a { color: var(--color-accent); }
a.cta {
  display: inline-block;
  padding: 0.75rem 1.25rem;
  background: var(--color-accent);
  color: #fff;
  text-decoration: none;
  border-radius: 0.25rem;
}
.product-list, .collection-list { list-style: none; padding: 0; display: grid; gap: 0.75rem; }
img { max-width: 100%; height: auto; }
table.attributes { border-collapse: collapse; }
table.attributes th, table.attributes td { text-align: left; padding: 0.25rem 0.75rem 0.25rem 0; }
form { display: grid; gap: 0.5rem; max-width: 30rem; }
.consent { display: flex; align-items: start; gap: 0.5rem; }
.policy-links { list-style: none; display: flex; gap: 1rem; padding: 0; }
details { border: 1px solid #ddd; border-radius: 0.25rem; padding: 0.5rem 0.75rem; margin-bottom: 0.5rem; }
summary { cursor: pointer; font-weight: 600; }
.faq-handoff { border: 1px solid var(--color-accent); padding: 0.75rem; border-radius: 0.25rem; }
[hidden] { display: none !important; }
@media (prefers-color-scheme: dark) {
  :root { --color-bg: #121212; --color-text: #f0f0f0; }
  a.cta { color: #121212; }
}
"""


FAQ_JS = """\
(function () {
  "use strict";

  function normalize(text) {
    return String(text).trim().toLowerCase().replace(/\\s+/g, " ");
  }

  function matchQuestion(query, entries) {
    var normQuery = normalize(query);
    if (!normQuery) {
      return { status: "no_match", id: null };
    }

    for (var i = 0; i < entries.length; i++) {
      var entry = entries[i];
      if (normalize(entry.question) === normQuery) {
        return { status: "matched", id: entry.id };
      }
      for (var a = 0; a < entry.aliases.length; a++) {
        if (normalize(entry.aliases[a]) === normQuery) {
          return { status: "matched", id: entry.id };
        }
      }
    }

    var candidates = [];
    for (var j = 0; j < entries.length; j++) {
      var e = entries[j];
      var haystacks = [normalize(e.question)].concat(e.aliases.map(normalize));
      var hit = haystacks.some(function (h) {
        return h && (normQuery.indexOf(h) !== -1 || h.indexOf(normQuery) !== -1);
      });
      if (hit) {
        candidates.push(e.id);
      }
    }
    var distinct = candidates.filter(function (id, idx) {
      return candidates.indexOf(id) === idx;
    });
    if (distinct.length === 1) {
      return { status: "matched", id: distinct[0] };
    }
    if (distinct.length > 1) {
      return { status: "ambiguous", id: null };
    }
    return { status: "no_match", id: null };
  }

  document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("faq-search-form");
    var input = document.getElementById("faq-search-input");
    var reset = document.getElementById("faq-search-reset");
    var status = document.getElementById("faq-status");
    var handoff = document.getElementById("faq-handoff");
    var detailsEls = Array.prototype.slice.call(document.querySelectorAll("#faq-entries details"));
    if (!form || !input || !status || !handoff) {
      return;
    }

    var entries = detailsEls.map(function (el) {
      var aliasesAttr = el.getAttribute("data-aliases") || "";
      return {
        id: el.getAttribute("data-faq-id"),
        question: el.getAttribute("data-question") || "",
        aliases: aliasesAttr ? aliasesAttr.split("|") : [],
        el: el,
      };
    });

    function showAll() {
      entries.forEach(function (e) {
        e.el.hidden = false;
        e.el.open = false;
      });
      handoff.hidden = true;
      status.textContent = "";
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var query = input.value;
      var result = matchQuestion(query, entries);

      if (result.status === "matched") {
        entries.forEach(function (e) {
          var isMatch = e.id === result.id;
          e.el.hidden = !isMatch;
          e.el.open = isMatch;
        });
        handoff.hidden = true;
        var matched = entries.filter(function (e) { return e.id === result.id; })[0];
        status.textContent = "Showing the approved answer for: " + (matched ? matched.question : "");
        if (matched) {
          matched.el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      } else {
        entries.forEach(function (e) {
          e.el.hidden = true;
          e.el.open = false;
        });
        handoff.hidden = false;
        status.textContent =
          result.status === "ambiguous"
            ? "That question matches more than one approved topic. Please use the contact link below."
            : "We do not have an approved answer for that yet. Please use the contact link below.";
      }
    });

    if (reset) {
      reset.addEventListener("click", function () {
        input.value = "";
        showAll();
      });
    }
  });
})();
"""
