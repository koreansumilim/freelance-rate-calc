#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RateLadder — Freelance Hourly Rate Calculator · 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-21"
DEPLOY_URL = "https://koreansumilim.github.io/freelance-rate-calc/"
PROMO_URL = "https://standby76.gumroad.com/l/shop-widgets-pack"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

KST = timezone(timedelta(hours=9))
results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close(); return port


def start_server():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []; self.page_errors = []; self.external_requests = []; self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console); page.on("pageerror", on_pageerror)
        page.on("request", on_request); page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def hide_toast(page):
    page.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.hidden = true; }")


def static_header(page, on):
    page.evaluate("(on) => { const h = document.querySelector('.site-header'); if (h) h.style.position = on ? 'static' : ''; }", on)


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: "Liberation Sans", Arial, sans-serif; background: #F6F7FE; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 50px 68px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(620px 420px at 100% 0%, #E6E0FF, transparent 66%), radial-gradient(560px 400px at 0% 100%, #DDF4EE, transparent 66%), #F6F7FE; }
      .topline { display:flex; justify-content:space-between; font-size:16px; font-weight:800; letter-spacing:2.5px; color:#6C7494; border-top:3px solid #1E2340; border-bottom:1px solid #CFD5EE; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:800; font-size:28px; color:#1E2340; margin-top:20px; }
      .brand b { color:#5D52D8; }
      .mark { width:54px; height:54px; border-radius:15px; background:#6E63E8; display:flex; align-items:center; justify-content:center; }
      .eyebrow { display:inline-block; margin-top:14px; padding:9px 18px; border-radius:999px; background:#FFFFFF; border:1px solid #D5CFFB; color:#5146C9; font-weight:800; font-size:20px; }
      h1 { font-weight:800; font-size:74px; line-height:1.05; letter-spacing:-3px; color:#1E2340; margin-top:14px; }
      h1 em { font-style:normal; color:#6E63E8; }
      p.sub { margin-top:12px; font-size:23px; color:#414A6B; }
      .chips { display:flex; gap:12px; margin-top:18px; flex-wrap:wrap; }
      .chips span { font-size:19px; font-weight:700; padding:9px 17px; border-radius:999px; border:1px solid #E4E7F5; background:#FFFFFF; color:#414A6B; }
      .chips span:nth-child(1){ background:#EEEBFE; border-color:#D5CFFB; color:#5146C9; }
      .chips span:nth-child(2){ background:#E3F7F1; border-color:#B8E8DC; color:#1E7A64; }
      .chips span:nth-child(3){ background:#FFEFE3; border-color:#F8D4BC; color:#A85D2D; }
      .tag { position:absolute; right:64px; top:150px; transform:rotate(4deg); background:#FFFFFF; border:1px solid #D5CFFB; border-radius:22px; padding:24px 26px; width:300px; box-shadow:0 24px 40px -26px rgba(40,44,100,.5); }
      .tag small { font-size:14px; font-weight:800; letter-spacing:1.5px; text-transform:uppercase; color:#6C7494; }
      .tag b { display:block; font-size:58px; color:#1E2340; margin-top:2px; letter-spacing:-2px; }
      .tag i { display:block; font-style:normal; font-size:18px; font-weight:800; color:#6E63E8; margin-top:4px; }
      .tag .bar { display:flex; height:13px; border-radius:999px; overflow:hidden; margin-top:14px; background:#EEF0FB; }
      .tag .bar span:nth-child(1){ width:60%; background:#6E63E8; } .tag .bar span:nth-child(2){ width:20%; background:#E08A55; } .tag .bar span:nth-child(3){ width:20%; background:#35A98D; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>RATELADDER</span><span>FREELANCE RATE CALCULATOR</span><span>2026 RATES · FREE</span></div>
        <div class="brand"><span class="mark"><svg width="34" height="34" viewBox="0 0 32 32"><path d="M8 22h4v-7H8zM14 22h4V11h-4zM20 22h4V7h-4z" fill="#FFFFFF"/></svg></span>Rate<b>Ladder</b></div>
        <div class="eyebrow">FREE · NO SIGN-UP · REVERSE YOUR INCOME TARGET</div>
        <h1 style="max-width:740px">Stop guessing your <em>freelance rate.</em></h1>
        <p class="sub">Taxes · expenses · profit buffer · real billable hours → your minimum viable rate</p>
      </div>
      <div class="chips"><span>$70k take-home</span><span>15.3% SE tax aware</span><span>Quote-ready rate</span><span>Day rate</span><span>100% in browser</span></div>
      <div class="tag"><small>Your minimum rate</small><b>$98/hr</b><i>Quote-ready $100/hr</i><div class="bar"><span></span><span></span><span></span></div></div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


# ----------------------------------------------------------------------------
# Independent Python reference model (Decimal)
# ----------------------------------------------------------------------------
def D(x):
    return Decimal(str(x))


def ceil_int(x):
    return int(Decimal(x).to_integral_value(rounding=ROUND_CEILING))


def ref_rate(inp):
    target = max(D(0), D(inp.get("target", 0)))
    expenses = max(D(0), D(inp.get("expenses", 0)))
    tax = min(max(D(inp.get("tax", 0)), D(0)), D(90)) / 100
    buffer = min(max(D(inp.get("buffer", 0)), D(0)), D(80)) / 100
    hours = min(max(D(inp.get("hours", 0.5)), D("0.5")), D(80))
    weeks = min(max(D(inp.get("weeks", 1)), D(1)), D(52))
    annual_hours = hours * weeks
    pre_tax = target / (1 - tax)
    tax_reserve = pre_tax - target
    subtotal = pre_tax + expenses
    revenue = subtotal / (1 - buffer)
    buffer_amt = revenue - subtotal
    raw_hourly = revenue / annual_hours
    hourly = ceil_int(raw_hourly - D("0.000000001"))
    quote = ceil_int(raw_hourly / 5 - D("0.000000001")) * 5
    if quote < hourly:
        quote = hourly
    day = ceil_int(raw_hourly * 8 - D("0.000000001"))
    return {
        "annualHours": float(annual_hours), "preTaxProfit": float(pre_tax), "taxReserve": float(tax_reserve),
        "revenueTarget": float(revenue), "bufferAmount": float(buffer_amt), "hourlyRaw": float(raw_hourly),
        "hourly": hourly, "quoteRate": quote, "dayRate": day,
        "monthlyRevenue": float(revenue / 12), "weeklyRevenue": float(revenue / weeks),
    }


def ref_takehome(inp):
    target = max(D(0), D(inp.get("target", 0)))
    expenses = max(D(0), D(inp.get("expenses", 0)))
    tax = min(max(D(inp.get("tax", 0)), D(0)), D(90)) / 100
    hours = min(max(D(inp.get("hours", 0.5)), D("0.5")), D(80))
    weeks = min(max(D(inp.get("weeks", 1)), D(1)), D(52))
    rate = max(D(0), D(inp.get("rate", 0)))
    annual_hours = hours * weeks
    revenue = rate * annual_hours
    taxable = max(D(0), revenue - expenses)
    t = taxable * tax
    return {"annualHours": float(annual_hours), "revenue": float(revenue), "tax": float(t), "takeHome": float(taxable - t)}


CASES = [
    {"target": 70000, "expenses": 6000, "tax": 25, "buffer": 15, "hours": 25, "weeks": 48},
    {"target": 45000, "expenses": 3000, "tax": 22, "buffer": 10, "hours": 20, "weeks": 48},
    {"target": 110000, "expenses": 10000, "tax": 30, "buffer": 20, "hours": 22, "weeks": 46},
    {"target": 0, "expenses": 0, "tax": 0, "buffer": 0, "hours": 40, "weeks": 52},
    {"target": 50000, "expenses": 0, "tax": 20, "buffer": 0, "hours": 30, "weeks": 50},
    {"target": 100000, "expenses": 12000, "tax": 35, "buffer": 10, "hours": 40, "weeks": 52},
    {"target": 25000, "expenses": 1500, "tax": 18.5, "buffer": 12, "hours": 15, "weeks": 44},
    {"target": 150000, "expenses": 25000, "tax": 40, "buffer": 25, "hours": 35, "weeks": 45},
    {"target": 60000, "expenses": 6000, "tax": 25, "buffer": 15, "hours": 1, "weeks": 1},
    {"target": 77777, "expenses": 4321, "tax": 27.3, "buffer": 13.7, "hours": 23.5, "weeks": 47.5},
]

TAKEHOME_CASES = [
    {"target": 70000, "expenses": 6000, "tax": 25, "hours": 25, "weeks": 48, "rate": 100},
    {"target": 70000, "expenses": 6000, "tax": 25, "hours": 25, "weeks": 48, "rate": 98},
    {"target": 70000, "expenses": 6000, "tax": 25, "hours": 25, "weeks": 48, "rate": 80},
    {"target": 45000, "expenses": 3000, "tax": 22, "hours": 20, "weeks": 48, "rate": 55},
    {"target": 50000, "expenses": 8000, "tax": 30, "hours": 30, "weeks": 40, "rate": 0},
    {"target": 90000, "expenses": 5000, "tax": 20, "hours": 30, "weeks": 48, "rate": 120},
]


def main():
    started = datetime.now(KST)
    os.makedirs(PREVIEWS, exist_ok=True)
    server, base = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])

            # ---------------- static ----------------
            def fetch(path):
                with urllib.request.urlopen(base + "/" + path, timeout=20) as r:
                    return r.status, r.headers.get("Content-Type", ""), r.read()

            st, ct, html_bytes = fetch("")
            html = html_bytes.decode("utf-8")
            check("static.root", "index.html HTTP 200 text/html", st == 200 and "text/html" in ct and len(html_bytes) > 15000, f"{st} {ct} {len(html_bytes)}b")
            for path, want in [("styles.css", "css"), ("app.js", "javascript"), ("config.js", "javascript"), ("robots.txt", "text/plain"), ("sitemap.xml", "xml")]:
                st, ct, body = fetch(path)
                check("static." + path, f"{path} HTTP 200 ({want})", st == 200 and want in ct, f"{st} {ct} {len(body)}b")
            check("static.nojekyll", ".nojekyll empty file", os.path.exists(os.path.join(ROOT, ".nojekyll")) and os.path.getsize(os.path.join(ROOT, ".nojekyll")) == 0)

            _, _, robots = fetch("robots.txt"); robots = robots.decode()
            check("seo.robots", "robots.txt Allow + Sitemap", "User-agent: *" in robots and "Allow: /" in robots and DEPLOY_URL + "sitemap.xml" in robots)
            _, _, sm = fetch("sitemap.xml"); smx = sm.decode()
            check("seo.sitemap", "sitemap.xml loc = deploy URL · lastmod 2026-12-21", f"<loc>{DEPLOY_URL}</loc>" in smx and "<lastmod>2026-12-21</lastmod>" in smx)

            # ---------------- SEO / meta ----------------
            title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
            check("seo.title", "title에 Freelance Hourly Rate Calculator + 2026", "Freelance Hourly Rate Calculator" in title and "2026" in title, title)
            desc = re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1)
            check("seo.description", "meta description 150자 내외 + freelance/billable/tax 포함", 70 <= len(desc) <= 330 and all(k in desc.lower() for k in ["freelance", "billable", "tax"]), f"{len(desc)}자")
            check("seo.canonical", "canonical = deploy URL", f'<link rel="canonical" href="{DEPLOY_URL}">' in html)
            check("seo.og", "OG title/description/url/image/type/locale", all(x in html for x in ['property="og:title"', 'property="og:description"', f'property="og:url" content="{DEPLOY_URL}"', f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:type" content="website"', 'property="og:image:width" content="1200"', 'property="og:image:height" content="630"']))
            check("seo.twitter", "twitter summary_large_image card", 'name="twitter:card" content="summary_large_image"' in html and 'name="twitter:image"' in html)
            check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
            check("seo.lang", "html lang=en + robots index,follow", '<html lang="en">' in html and 'name="robots" content="index, follow"' in html)

            # JSON-LD
            blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
            lds = [json.loads(b) for b in blocks]
            faq_ld = next((x for x in lds if x.get("@type") == "FAQPage"), None)
            app_ld = next((x for x in lds if x.get("@type") == "WebApplication"), None)
            check("seo.jsonld.faq", "JSON-LD FAQPage 10문항", faq_ld is not None and len(faq_ld["mainEntity"]) == 10, f"{len(faq_ld['mainEntity']) if faq_ld else 0}")
            check("seo.jsonld.app", "JSON-LD WebApplication + free offer", app_ld is not None and app_ld.get("url") == DEPLOY_URL and app_ld.get("inLanguage") == "en")
            vis_q = re.findall(r"<summary>(.*?)</summary>", html)
            ld_q = [q["name"] for q in faq_ld["mainEntity"]] if faq_ld else []
            check("seo.faq_match", "화면 FAQ 10문항 ↔ JSON-LD 질문 완전 일치", len(vis_q) == 10 and [v.replace("&amp;", "&") for v in vis_q] == ld_q, f"{len(vis_q)} vs {len(ld_q)}")

            # ---------------- Playwright desktop ----------------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            tracker = ConsoleTracker(base)
            page = ctx.new_page(); tracker.attach(page, "desktop")
            page.goto(base, wait_until="load"); page.wait_for_timeout(300)

            pol = page.evaluate("() => window.FreelanceRateCalc.POLICY")
            check("policy.updated", "POLICY 기준일 2026-12-21 · US SE tax 15.3% · SS wage base 184,500", pol["updated"] == "2026-12-21" and pol["selfEmploymentTaxRate"] == 0.153 and pol["socialSecurityWageBase2026"] == 184500)
            check("policy.currencies", "통화 6종(USD/EUR/GBP/CAD/AUD/JPY)", set(pol["currencies"].keys()) == {"USD", "EUR", "GBP", "CAD", "AUD", "JPY"})

            # engine vs python
            ok_cnt = 0
            for i, c in enumerate(CASES):
                js = page.evaluate("(c) => { const r = window.FreelanceRateCalc.calcRate(c); return {annualHours:r.annualHours, preTaxProfit:r.preTaxProfit, taxReserve:r.taxReserve, revenueTarget:r.revenueTarget, bufferAmount:r.bufferAmount, hourlyRaw:r.hourlyRaw, hourly:r.hourly, quoteRate:r.quoteRate, dayRate:r.dayRate, monthlyRevenue:r.monthlyRevenue, weeklyRevenue:r.weeklyRevenue}; }", c)
                exp = ref_rate(c)
                same = all(abs(js[k] - exp[k]) <= 0.05 if isinstance(exp[k], float) else js[k] == exp[k] for k in exp)
                ok_cnt += 1 if same else 0
                if not same:
                    check(f"engine.rate.{i}", f"calcRate case {i}", False, f"js={js} exp={exp}")
            check("engine.rate_cases", f"calcRate 독립 Python 대조 {len(CASES)}케이스", ok_cnt == len(CASES), f"{ok_cnt}/{len(CASES)}")

            ok_t = 0
            for i, c in enumerate(TAKEHOME_CASES):
                js = page.evaluate("(c) => { const r = window.FreelanceRateCalc.calcTakeHome(c); return {annualHours:r.annualHours, revenue:r.revenue, tax:r.tax, takeHome:r.takeHome}; }", c)
                exp = ref_takehome(c)
                same = all(abs(js[k] - exp[k]) <= 0.05 for k in exp)
                ok_t += 1 if same else 0
                if not same:
                    check(f"engine.takehome.{i}", f"calcTakeHome case {i}", False, f"js={js} exp={exp}")
            check("engine.takehome_cases", f"calcTakeHome 독립 Python 대조 {len(TAKEHOME_CASES)}케이스", ok_t == len(TAKEHOME_CASES), f"{ok_t}/{len(TAKEHOME_CASES)}")

            # default DOM
            check("dom.default_rate", "기본값($70k·25%·$6k·15%·25h·48w) → 최소 시급 $98/hr", page.get_attribute("#rate-value", "data-rate") == "98" and "$98" in page.inner_text("#rate-value"), page.inner_text("#rate-value"))
            check("dom.default_badges", "배지: Quote-ready $100/hr · Day rate $780 · 25 hrs/wk × 48 wks", "Quote-ready $100/hr" in page.inner_text("#result-badges") and "Day rate $780" in page.inner_text("#result-badges") and "25 hrs/wk × 48 wks" in page.inner_text("#result-badges"), page.inner_text("#result-badges").replace("\n", " / "))
            bd = page.inner_text("#breakdown")
            check("dom.default_breakdown", "내역: Revenue target $116,863 · Tax reserve $23,333 · Buffer $17,529 · 1,200 hrs", all(t in bd.replace("\n", " ") for t in ["$70,000", "$23,333", "$6,000", "$17,529", "$116,863", "1,200 hrs", "$98/hr"]), bd.replace("\n", " / ")[:220])
            check("dom.default_note", "raw $97.39/hr → minimum $98/hr · quote-ready $100/hr", "$97.39/hr" in page.inner_text("#result-note") and "$98/hr" in page.inner_text("#result-note") and "$100/hr" in page.inner_text("#result-note"), page.inner_text("#result-note"))
            grid = page.inner_text("#result-grid").replace("\n", " ")
            check("dom.default_grid", "월 $9,739 · 주 $2,435 · 일 $780 · quote $100/hr", "$9,739" in grid and "$2,435" in grid and "$780" in grid and "$100/hr" in grid, grid[:180])
            check("dom.reverse_default", "역산 기본 $100/hr → take-home $85,500 · 목표보다 $15,500 초과", page.get_attribute("#reverse-takehome", "data-amount") == "85500" and "85,500" in page.inner_text("#reverse-takehome") and "15,500" in page.inner_text("#reverse-note"), page.inner_text("#reverse-note"))
            page.fill("#check-rate", "80"); page.wait_for_timeout(100)
            check("dom.reverse_below", "$80/hr → take-home $67,500 · 목표보다 $2,500 부족 안내", page.get_attribute("#reverse-takehome", "data-amount") == "67500" and "$2,500" in page.inner_text("#reverse-note") and "short" in page.inner_text("#reverse-note"), page.inner_text("#reverse-note"))

            # presets & chips & currency
            page.click('.preset[data-preset="starter"]'); page.wait_for_timeout(120)
            exp = ref_rate({"target": 45000, "expenses": 3000, "tax": 22, "buffer": 10, "hours": 20, "weeks": 48})
            check("dom.preset_starter", f"New freelancer 프리셋 → ${exp['hourly']}/hr · quote ${exp['quoteRate']}", page.get_attribute("#rate-value", "data-rate") == str(exp["hourly"]) and f"${exp['quoteRate']}/hr" in page.inner_text("#result-badges"), page.inner_text("#rate-value"))
            page.click('.preset[data-preset="consultant"]'); page.wait_for_timeout(120)
            exp = ref_rate({"target": 110000, "expenses": 10000, "tax": 30, "buffer": 20, "hours": 22, "weeks": 46})
            check("dom.preset_consultant", f"Consultant 프리셋 → ${exp['hourly']}/hr", page.get_attribute("#rate-value", "data-rate") == str(exp["hourly"]), page.inner_text("#rate-value"))
            page.click("#calc-reset"); page.wait_for_timeout(120)
            check("dom.reset", "Reset to example → $98/hr 복귀", page.get_attribute("#rate-value", "data-rate") == "98")
            page.click('.chip-btn[data-target="100000"]'); page.wait_for_timeout(120)
            exp = ref_rate({"target": 100000, "expenses": 6000, "tax": 25, "buffer": 15, "hours": 25, "weeks": 48})
            check("dom.chip_target", f"목표 $100k 칩 → ${exp['hourly']}/hr", page.input_value("#target-income") == "100000" and page.get_attribute("#rate-value", "data-rate") == str(exp["hourly"]), page.inner_text("#rate-value"))
            page.select_option("#currency", "EUR"); page.wait_for_timeout(120)
            check("dom.currency", "EUR 전환 → € 기호 표시", "€" in page.inner_text("#rate-value") and "€" in page.inner_text("#breakdown"), page.inner_text("#rate-value"))
            page.click("#calc-reset"); page.wait_for_timeout(100)

            # zero / guard
            page.fill("#billable-hours", "0"); page.wait_for_timeout(100)
            check("dom.guard_hours", "billable hours 0 입력 → 0.5로 보정되어 무한대·NaN 없음", "NaN" not in page.inner_text("#result-card") and "Infinity" not in page.inner_text("#result-card"))
            page.click("#calc-reset"); page.wait_for_timeout(100)

            # copy & link & query restore
            page.click("#copy-result"); page.wait_for_timeout(200)
            clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_summary", "Copy summary → 클립보드에 최소 $98/hr·quote $100/hr 포함", "Minimum rate: $98/hr" in clip and "Quote-ready: $100/hr" in clip and "RateLadder" in clip, clip[:160].replace("\n", " | "))
            hide_toast(page)
            page.fill("#target-income", "80000"); page.wait_for_timeout(120)
            page.click("#copy-link"); page.wait_for_timeout(200)
            link_clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_link", "Copy link → income=80000·cur=USD 쿼리 포함 URL", "income=80000" in link_clip and "hours=25" in link_clip and "cur=USD" in link_clip, link_clip[-140:])
            hide_toast(page)
            page.goto(base + "/?cur=GBP&income=52000&exp=4000&tax=20&hours=30&weeks=46&buffer=10&rate=75", wait_until="load"); page.wait_for_timeout(250)
            exp = ref_rate({"target": 52000, "expenses": 4000, "tax": 20, "buffer": 10, "hours": 30, "weeks": 46})
            check("dom.query_restore", f"공유 링크 진입 복원(GBP) → £{exp['hourly']}/hr · check-rate 75", page.input_value("#currency") == "GBP" and page.input_value("#target-income") == "52000" and page.get_attribute("#rate-value", "data-rate") == str(exp["hourly"]) and page.input_value("#check-rate") == "75", page.inner_text("#rate-value"))
            page.goto(base, wait_until="load"); page.wait_for_timeout(250)

            # promo card
            check("promo.visible", "추천 상품 카드(ShopWidget Pack) 첫 화면 노출 · 활성 상태", page.locator("#promo-card").is_visible() and page.get_attribute("#promo-slot", "data-slot-state") == "active")
            check("promo.link", f"CTA: {PROMO_URL} · target=_blank · rel=noopener sponsored", page.get_attribute("#promo-cta", "href") == PROMO_URL and page.get_attribute("#promo-cta", "target") == "_blank" and page.get_attribute("#promo-cta", "rel") == "noopener sponsored", page.get_attribute("#promo-cta", "href"))
            prom_txt = page.inner_text("#promo-card")
            check("promo.copy", "카피: $12 one-time · 5 widgets · ShopWidget Pack", all(t in prom_txt for t in ["ShopWidget Pack", "$12 one-time", "5 plug-and-play"]), prom_txt.replace("\n", " | ")[:160])
            form_box = page.locator(".calc-form-card").bounding_box(); prom_box = page.locator("#promo-card").bounding_box()
            check("promo.below_form", "추천 카드가 입력 폼 카드 바로 아래(첫 화면 동선)", prom_box and form_box and prom_box["y"] >= form_box["y"] + form_box["height"] - 1 and prom_box["y"] < 1600, f"form bottom={form_box['y'] + form_box['height']:.0f} promo y={prom_box['y']:.0f}")
            check("promo.no_coupang", "영문 웹툴에 쿠팡 배너 없음 (coupang 문자열 0건)", "쿠팡" not in html and "coupang" not in html.lower())
            page.locator("#promo-slot").screenshot(path=os.path.join(PREVIEWS, "promo.png"))
            # disabled state via config override
            dctx = browser.new_context(viewport={"width": 1280, "height": 900})
            dp = dctx.new_page()
            dp.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body="window.FREELANCE_RATE_CONFIG={siteUrl:'https://koreansumilim.github.io/freelance-rate-calc/',promoCard:{enabled:false,url:''}};"))
            dp.goto(base, wait_until="load"); dp.wait_for_timeout(200)
            check("promo.disabled", "config promoCard enabled:false → 슬롯 숨김(off)·카드 없음", dp.get_attribute("#promo-slot", "data-slot-state") == "off" and dp.locator("#promo-card").count() == 0 and not dp.locator("#promo-slot").is_visible())
            dctx.close()

            # ---------------- layout desktop ----------------
            def layout_checks(pg, label, expected_w):
                ov = overflow_info(pg)
                metrics[label + "_landing"] = ov
                check(f"layout.{label}.landing", f"{label} 초기 화면 가로 스크롤 0 ({expected_w}px)", ov["docScrollWidth"] <= expected_w and ov["innerWidth"] == expected_w and not ov["offenders"], f"scrollWidth={ov['docScrollWidth']} / inner={ov['innerWidth']} / 넘침={len(ov['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
                pg.wait_for_timeout(100)
                ov2 = overflow_info(pg)
                check(f"layout.{label}.faq_open", f"{label} FAQ 모두 펼침 가로 스크롤 0", ov2["docScrollWidth"] <= expected_w and not ov2["offenders"], f"scrollWidth={ov2['docScrollWidth']} / 넘침={len(ov2['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = false)")

            layout_checks(page, "desktop", 1280)
            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(120)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
            page.locator("#result-card").screenshot(path=os.path.join(PREVIEWS, "result.png"))

            # ---------------- mobile ----------------
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mtracker = ConsoleTracker(base)
            mp = mctx.new_page(); mtracker.attach(mp, "mobile")
            mp.goto(base, wait_until="load"); mp.wait_for_timeout(250)
            static_header(mp, True)
            layout_checks(mp, "mobile", 390)
            check("layout.mobile.rate", "모바일 기본 $98/hr · 추천 카드 노출", mp.get_attribute("#rate-value", "data-rate") == "98" and mp.locator("#promo-card").is_visible())
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
            mp.locator("#result-card").scroll_into_view_if_needed(); mp.wait_for_timeout(120)
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_result.png"))
            ov_after = overflow_info(mp)
            check("layout.mobile.result_overflow", "모바일 결과 영역 가로 스크롤 0", ov_after["docScrollWidth"] <= 390 and not ov_after["offenders"], f"scrollWidth={ov_after['docScrollWidth']}")
            btn_h = mp.locator("#calc-submit").bounding_box()["height"]
            check("layout.mobile.tap_target", "모바일 계산 버튼 높이 44px 이상", btn_h >= 44, f"{btn_h:.0f}px")

            # ---------------- runtime ----------------
            all_console = tracker.console_errors + mtracker.console_errors
            all_pageerr = tracker.page_errors + mtracker.page_errors
            all_ext = tracker.external_requests + mtracker.external_requests
            all_fail = tracker.failed_requests + mtracker.failed_requests
            metrics.update({"console_errors": all_console, "page_errors": all_pageerr, "external_requests": all_ext, "failed_requests": all_fail})
            check("runtime.console", "콘솔 에러 0", len(all_console) == 0, str(all_console[:5]))
            check("runtime.pageerror", "페이지 예외 0", len(all_pageerr) == 0, str(all_pageerr[:5]))
            check("runtime.external", "외부 네트워크 요청 0", len(all_ext) == 0, str(all_ext[:5]))
            check("runtime.failed", "리소스 로드 실패 0", len(all_fail) == 0, str(all_fail[:5]))

            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            check("preview.og", "OG 이미지 previews/og.png 생성 (1200×630)", os.path.exists(og_path) and os.path.getsize(og_path) > 8000, f"{os.path.getsize(og_path)}b")

            mctx.close(); ctx.close(); browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    finished = datetime.now(KST)
    report = {"generated_at": finished.isoformat(), "today": TODAY, "deploy_url": DEPLOY_URL, "passed": passed, "failed": failed, "total": len(results), "metrics": metrics, "results": results}
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 70)
    print(f"결과: {passed} / {len(results)} 통과 · 실패 {failed} · 소요 {(finished - started).total_seconds():.1f}s")
    if failed:
        print("실패 목록:")
        for r in results:
            if not r["ok"]:
                print(f" - {r['id']}: {r['name']} :: {r['detail']}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
